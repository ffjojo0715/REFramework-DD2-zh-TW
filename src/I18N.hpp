#pragma once

// 轻量翻译层：词典为纯文本 TSV，与 Lua 汉化层共用同一份词条文件。
// 设计原则：词典缺失或未命中时一律原样返回英文，绝不改变原有界面行为。
//
// 【为什么是 header-only】
// 本工程用 cmkr（cmake.toml）生成 CMakeLists.txt，源码清单在生成时就被展开成
// 显式列表并随仓库提交。新增 .cpp 不会自动进入清单，CI 上会链接失败
// （LNK2019: unresolved external symbol i18n::tr）。
// 改成全 inline 的头文件可彻底绕开构建系统的文件清单问题。

#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <mutex>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

namespace i18n {
namespace detail {
    // 头文件里的全局状态：用函数内 static 保证整个进程只有一份实例
    struct State {
        std::mutex mutex{};
        std::unordered_map<std::string, std::string> dict{};
        std::filesystem::path persistent_dir{};
        std::string language{"English"};
    };

    inline State& state() {
        static State s{};
        return s;
    }

    // 词典文件里的转义序列还原：\n \t \\ 以及 \" 之外的字符原样保留
    inline std::string unescape(std::string_view s) {
        std::string out{};
        out.reserve(s.size());

        for (size_t i = 0; i < s.size(); ++i) {
            if (s[i] == '\\' && i + 1 < s.size()) {
                switch (s[i + 1]) {
                case 'n':
                    out += '\n';
                    ++i;
                    break;
                case 't':
                    out += '\t';
                    ++i;
                    break;
                case '\\':
                    out += '\\';
                    ++i;
                    break;
                default:
                    out += s[i + 1]; // 例如 \" -> "
                    ++i;
                    break;
                }
            } else {
                out += s[i];
            }
        }

        return out;
    }

    inline bool load_from_file(const std::filesystem::path& path) {
        std::ifstream file(path);

        if (!file) {
            return false;
        }

        std::unordered_map<std::string, std::string> dict{};
        std::string line{};

        while (std::getline(file, line)) {
            if (!line.empty() && line.back() == '\r') {
                line.pop_back();
            }

            if (line.empty() || line[0] == '#') {
                continue;
            }

            const auto tab = line.find('\t');

            if (tab == std::string::npos) {
                continue;
            }

            auto key = unescape(std::string_view{line}.substr(0, tab));
            auto value = unescape(std::string_view{line}.substr(tab + 1));

            if (!key.empty()) {
                dict[std::move(key)] = std::move(value);
            }
        }

        {
            std::scoped_lock _{state().mutex};
            state().dict = std::move(dict);
        }

        return true;
    }
} // namespace detail

// 扫描 <persistent_dir>/reframework/lang/*.txt，返回可用语言代码列表
inline std::vector<std::string> get_available_languages(const std::filesystem::path& persistent_dir) {
    std::vector<std::string> languages{};

    const auto lang_dir = persistent_dir / "reframework" / "lang";
    std::error_code ec{};

    if (!std::filesystem::is_directory(lang_dir, ec)) {
        return languages;
    }

    for (const auto& entry : std::filesystem::directory_iterator(lang_dir, ec)) {
        if (entry.is_regular_file(ec) && entry.path().extension() == ".txt") {
            languages.push_back(entry.path().stem().string());
        }
    }

    std::sort(languages.begin(), languages.end());
    return languages;
}

// 设置当前语言（"English" 表示关闭翻译），会自动 (重新) 加载词典
inline void set_language(std::string_view language) {
    std::filesystem::path lang_dir{};

    {
        std::scoped_lock _{detail::state().mutex};
        detail::state().language = std::string{language};
        lang_dir = detail::state().persistent_dir / "reframework" / "lang";
    }

    if (language.empty() || language == "English") {
        std::scoped_lock _{detail::state().mutex};
        detail::state().dict.clear();
        return;
    }

    detail::load_from_file(lang_dir / (std::string{language} + ".txt"));
}

// 初始化翻译系统；persistent_dir 通常是游戏目录或 %APPDATA%/REFramework
inline void init(const std::filesystem::path& persistent_dir) {
    {
        std::scoped_lock _{detail::state().mutex};
        detail::state().persistent_dir = persistent_dir;
    }

    // 目录不存在时创建，方便用户直接把词典丢进去
    const auto lang_dir = persistent_dir / "reframework" / "lang";
    std::error_code ec{};
    std::filesystem::create_directories(lang_dir, ec);

    std::string current{};
    {
        std::scoped_lock _{detail::state().mutex};
        current = detail::state().language;
    }

    set_language(current);
}

inline std::string get_language() {
    std::scoped_lock _{detail::state().mutex};
    return detail::state().language;
}

// 翻译词条；未命中时返回原文
inline std::string tr(std::string_view key) {
    if (key.empty()) {
        return std::string{key};
    }

    std::scoped_lock _{detail::state().mutex};

    if (detail::state().dict.empty()) {
        return std::string{key};
    }

    const auto it = detail::state().dict.find(std::string{key});

    if (it == detail::state().dict.end() || it->second.empty()) {
        // 内部名常带 _V2 / _V3 版本后缀，去掉后再试一次
        const std::string key_str{key};
        const auto underscore = key_str.rfind("_V");

        // "_V" 之后至少还要有一个字符（数字），否则没有去后缀的必要
        if (underscore != std::string::npos && underscore + 2 < key_str.size()) {
            bool all_digits = true;

            for (size_t i = underscore + 2; i < key_str.size(); ++i) {
                if (!std::isdigit(static_cast<unsigned char>(key_str[i]))) {
                    all_digits = false;
                    break;
                }
            }

            if (all_digits) {
                const auto it2 = detail::state().dict.find(key_str.substr(0, underscore));

                if (it2 != detail::state().dict.end()) {
                    return it2->second;
                }
            }
        }

        return key_str;
    }

    return it->second;
}
} // namespace i18n
