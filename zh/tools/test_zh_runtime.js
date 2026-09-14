// 用 fengari 真实执行汉化器脚本，验证翻译是否生效（而非只验语法）
const fs = require('fs');
const path = require('path');
const { lua, lauxlib, lualib, to_luastring } = require('fengari');

const DIST = 'D:/workspace/projects/2026-09-14-reframework-zh/dist';
process.chdir(DIST);

const harness = `
-- ===== mock 环境 =====
imgui = {}
local log = {}
local function rec(s) log[#log + 1] = tostring(s) end

function imgui.text(s) rec("text:" .. tostring(s)) end
function imgui.text_colored(s, c) rec("text_colored:" .. tostring(s)) end
function imgui.checkbox(s, v) rec("checkbox:" .. tostring(s)); return false, v end
function imgui.button(s) rec("button:" .. tostring(s)); return false end
function imgui.begin_window(s, o, f) rec("begin_window:" .. tostring(s)); return true end
function imgui.tree_node(s) rec("tree_node:" .. tostring(s)); return true end
function imgui.tree_pop() end
function imgui.combo(s, sel, vals, ...)
    rec("combo_label:" .. tostring(s))
    if type(vals) == "table" then rec("combo_items:" .. table.concat(vals, "|")) end
    return false, sel
end

re = {}
function re.on_draw_ui(fn) re._ui = fn end
function re.msg(s) rec("msg:" .. tostring(s)) end

-- fengari 的 io 库不完整，这里用 loadfile 探测文件存在性即可（真实读取仍走 loadfile）
local real_loadfile = loadfile
io = {
    open = function(p, m)
        if real_loadfile(p) then
            return { close = function() end, write = function() return true end }
        end
        return nil
    end,
}

-- ===== 载入汉化器 =====
local chunk, err = loadfile("reframework/autorun/000_zh_cn.lua")
if not chunk then error("loadfile failed: " .. tostring(err)) end
local ZH = chunk()

-- ===== 用例 =====
imgui.text("Configuration")
imgui.checkbox("Enabled", true)
imgui.begin_window("Script Generated UI")
imgui.button("Reset Stats")
imgui.text_colored("Invalid address", 0)

-- 下拉框：标签 + 选项都要翻
imgui.combo("Sort by", 0, {"Name", "Address"})

-- 未命中应回退英文
imgui.text("SomeTotallyUnknownLabel")

-- 版本后缀剥离
imgui.text("Transparency_V2")

-- 非字符串参数不应报错
imgui.text(123)

-- 关掉开关后应原样输出
ZH.ENABLED = false
imgui.text("Configuration")
ZH.ENABLED = true
imgui.text("Configuration")

-- 词典规模
local n = 0
if type(ZH) == "table" and ZH.translate then
    imgui.text("")
end

__result = table.concat(log, "\\n")
__ok = "1"
`;

const L = lauxlib.luaL_newstate();
lualib.luaL_openlibs(L);

const rc = lauxlib.luaL_dostring(L, to_luastring(harness));
if (rc !== lua.LUA_OK) {
    const err = lua.lua_tojsstring(L, -1);
    console.log('RUN ERROR:', err);
    process.exit(1);
}

lua.lua_getglobal(L, to_luastring('__result'));
const result = lua.lua_tojsstring(L, -1) || '';
console.log('--- 调用记录 ---');
console.log(result);

// ===== 断言 =====
const lines = result.split('\n');
const cases = [
    ['text:配置', '内置文案 Configuration -> 配置'],
    ['checkbox:启用', '选项名 Enabled -> 启用'],
    ['begin_window:脚本生成界面', '窗口标题 Script Generated UI -> 脚本生成界面'],
    ['button:重置统计', '按钮 Reset Stats -> 重置统计'],
    ['text_colored:无效地址', '带色文本 Invalid address -> 无效地址'],
    ['combo_label:排序方式', '下拉标签 Sort by -> 排序方式'],
    ['combo_items:名称|地址', '下拉选项逐项翻译 Name|Address -> 名称|地址'],
    ['text:SomeTotallyUnknownLabel', '未命中回退英文'],
    ['text:透明度', '_V2 后缀剥离后命中'],
    ['text:123', '非字符串参数不报错'],
];

let pass = 0, fail = 0;
for (const [needle, name] of cases) {
    if (lines.includes(needle)) { pass++; console.log(`PASS  ${name}`); }
    else { fail++; console.log(`FAIL  ${name}  (期望: ${needle})`); }
}

// 开关：应出现一次英文 Configuration（关闭时）和两次中文（前后各一次）
const enCount = lines.filter(l => l === 'text:Configuration').length;
const zhCount = lines.filter(l => l === 'text:配置').length;
if (enCount === 1 && zhCount === 2) { pass++; console.log('PASS  开关生效（关闭时不翻译，恢复后继续翻译）'); }
else { fail++; console.log(`FAIL  开关异常 英文=${enCount} 中文=${zhCount}`); }

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail === 0 ? 0 : 1);
