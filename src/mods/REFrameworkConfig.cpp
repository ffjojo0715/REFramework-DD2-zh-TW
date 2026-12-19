#include "../REFramework.hpp"

#include <windows.h>

#include "I18N.hpp"
#include "REFrameworkConfig.hpp"

// 解决"菜单是英文、找不到语言开关"的鸡生蛋问题：
// 系统 UI 语言是中文时，若对应词典已安装则默认启用中文，用户无需先在英文菜单里找开关。
static std::string detect_default_language(const std::vector<std::string>& available) {
    std::vector<std::string> wanted{};

    if (PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_CHINESE) {
        if (SUBLANGID(GetUserDefaultUILanguage()) == SUBLANG_CHINESE_TRADITIONAL) {
            wanted = {"zh-TW", "zh-HK", "zh-CN"};
        } else {
            wanted = {"zh-CN", "zh-TW", "zh-HK"};
        }
    }

    for (const auto& w : wanted) {
        for (const auto& a : available) {
            if (a == w) {
                return w;
            }
        }
    }

    return "English";
}

std::shared_ptr<REFrameworkConfig>& REFrameworkConfig::get() {
     static std::shared_ptr<REFrameworkConfig> instance{std::make_shared<REFrameworkConfig>()};
     return instance;
}

std::optional<std::string> REFrameworkConfig::on_initialize() {
    namespace fs = std::filesystem;
    fonts.clear();
    fonts.push_back("DEFAULT");

    const auto fonts_path = REFramework::get_persistent_dir() / "reframework" / "fonts";
    fs::create_directories(fonts_path);

    for (const auto& entry : fs::directory_iterator(fonts_path)) {
        if (fs::is_regular_file(entry)) {
            const auto ext = entry.path().extension();
            if (ext == ".otf" || ext == ".ttf" || ext == ".ttc") {
                fonts.push_back(entry.path().filename().string());
            }
        }
    }

    m_font_file = ModComboString::create(generate_name("FontFile"), fonts, "DEFAULT");

    g_framework->set_font(m_font_file->value());

    m_options.push_back(*m_font_file);

    // 语言：English + 已安装的词典文件
    i18n::init(REFramework::get_persistent_dir());

    std::vector<std::string> languages{"English"};

    for (const auto& lang : i18n::get_available_languages(REFramework::get_persistent_dir())) {
        if (lang != "English") {
            languages.push_back(lang);
        }
    }

    m_language = ModComboString::create(generate_name("Language"), languages, detect_default_language(languages));

    i18n::set_language(m_language->value());

    m_options.push_back(*m_language);

    return Mod::on_initialize();
}

void REFrameworkConfig::on_draw_ui() {
    if (!ImGui::CollapsingHeader(i18n::tr("Configuration").c_str())) {
        return;
    }

    ImGui::TreePush("Configuration");

    bool changed = false;

    changed |= m_menu_key->draw("Menu Key");
    changed |= m_show_cursor_key->draw("Show Cursor Key");
    changed |= m_remember_menu_state->draw("Remember Menu Open/Closed State");
    changed |= m_always_show_cursor->draw("Draw Cursor With Menu Open");

    if (m_font_file->draw("Font")) {
        g_framework->set_font(m_font_file->value());
        changed = true;
    }

    if (m_language != nullptr && m_language->draw("Language")) {
        i18n::set_language(m_language->value());
        changed = true;
    }

    if (m_font_size->draw("Font Size")) {
        g_framework->set_font_size(m_font_size->value());

        const auto display_size = g_framework->get_main_window_display_size();
        if (display_size.x > 0.0f && display_size.y > 0.0f) {
            set_ui_layout_state(
                static_cast<int32_t>(display_size.x),
                static_cast<int32_t>(display_size.y),
                g_framework->get_font_size());
        }

        changed = true;
    }

    if (changed) {
        g_framework->request_save_config();
    }

    ImGui::TreePop();
}

void REFrameworkConfig::on_frame() {
    if (m_show_cursor_key->is_key_down_once()) {
        m_always_show_cursor->toggle();
    }
}

void REFrameworkConfig::on_config_load(const utility::Config& cfg) {
    for (IModValue& option : m_options) {
        option.config_load(cfg);
    }

    if (m_remember_menu_state->value()) {
        g_framework->set_draw_ui(m_menu_open->value(), false);
    }
    
    g_framework->set_font(m_font_file->value());
    const auto saved_font_size = m_ui_font_size->value() > 0.0f
        ? m_ui_font_size->value()
        : static_cast<float>(m_font_size->value());
    g_framework->set_font_size_for_display(saved_font_size, static_cast<float>(m_ui_monitor_height->value()));

    if (m_language != nullptr) {
        i18n::set_language(m_language->value());
    }
}

void REFrameworkConfig::on_config_save(utility::Config& cfg) {
    for (IModValue& option : m_options) {
        option.config_save(cfg);
    }
}
