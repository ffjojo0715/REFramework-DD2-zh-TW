// 用真实词典 + 真实模组绘制调用做端到端验证。
// 模拟的是 <游戏目录>/reframework/autorun/ 下两个模组的实际 UI 代码。
const { lua, lauxlib, lualib, to_luastring } = require('fengari');

const DIST = 'D:/workspace/projects/2026-09-14-reframework-zh/dist';
process.chdir(DIST);

const harness = `
imgui = {}
local log = {}
local function rec(s) log[#log + 1] = tostring(s) end

function imgui.text(s) rec("text:" .. tostring(s)) end
function imgui.checkbox(s, v) rec("checkbox:" .. tostring(s)); return false, v end
function imgui.slider_float(s, v, a, b) rec("slider:" .. tostring(s)); return false, v end
function imgui.tree_node(s) rec("tree:" .. tostring(s)); return true end
function imgui.tree_pop() end

re = {}
function re.on_draw_ui(fn) re._ui = fn end
function re.msg(s) end
local real_loadfile = loadfile
io = { open = function(p, m)
    if real_loadfile(p) then return { close = function() end, write = function() return true end } end
    return nil
end }

local chunk, err = loadfile("reframework/autorun/000_zh_cn.lua")
if not chunk then error("loadfile failed: " .. tostring(err)) end
local ZH = chunk()

-- ===== 复刻 autopickup v1.4 的真实绘制代码 =====
local MOD_NAME_A = "autopickup"
local VERSION_A  = "1.4"
if imgui.tree_node(string.format("%s v%s", MOD_NAME_A, VERSION_A)) then
    imgui.checkbox("Enable autopickup", true)
    imgui.checkbox("Pickup treasure", true)
    imgui.checkbox("Pickup medicine / ground cherry", true)
    imgui.checkbox("Pickup item", true)
    imgui.slider_float("Remote max distance (m)", 10.0, 0.0, 100.0)
    imgui.tree_pop()
end

-- ===== 复刻 onimusha_hidden_box_map v1.0 的真实绘制代码 =====
local MOD_NAME_B = "HiddenBoxMapReveal"
local VERSION_B  = "1.0"
if imgui.tree_node(MOD_NAME_B .. " v" .. VERSION_B) then
    imgui.checkbox("Enable hidden box map reveal", false)
    imgui.tree_pop()
end

-- 版本号变化时前缀规则仍应生效
imgui.tree_node("autopickup v2.0.1")
-- 不含版本号的字符串不应被前缀规则误伤
imgui.text("Save vanguard")
-- 模组名单独出现（下拉/日志等场景）
imgui.text("autopickup")

__result = table.concat(log, "\\n")
`;

const L = lauxlib.luaL_newstate();
lualib.luaL_openlibs(L);
const rc = lauxlib.luaL_dostring(L, to_luastring(harness));
if (rc !== lua.LUA_OK) {
    console.log('RUN ERROR:', lua.lua_tojsstring(L, -1));
    process.exit(1);
}
lua.lua_getglobal(L, to_luastring('__result'));
const result = lua.lua_tojsstring(L, -1) || '';
console.log('--- 实际绘制出的文本 ---');
console.log(result);
console.log();

const lines = result.split('\n');
const cases = [
    ['tree:自动拾取 v1.4', '树标题 autopickup v1.4 -> 自动拾取 v1.4'],
    ['checkbox:启用自动拾取', 'Enable autopickup'],
    ['checkbox:拾取宝箱', 'Pickup treasure'],
    ['checkbox:拾取药品 / 灯笼果', 'Pickup medicine / ground cherry'],
    ['checkbox:拾取道具', 'Pickup item'],
    ['slider:远程拾取最大距离（米）', 'Remote max distance (m)'],
    ['tree:隐藏宝箱地图 v1.0', '树标题 HiddenBoxMapReveal v1.0'],
    ['checkbox:在地图上显示隐藏宝箱', 'Enable hidden box map reveal'],
    ['tree:自动拾取 v2.0.1', '版本号变化后前缀规则仍生效'],
    // 安全性：不含版本号时不应被前缀规则改动
    ['text:Save vanguard', '“Save vanguard” 前缀不在词典，应保持原样'],
    ['text:自动拾取', '模组名单独出现时直译'],
];

let pass = 0, fail = 0;
for (const [needle, name] of cases) {
    if (lines.includes(needle)) { pass++; console.log(`PASS  ${name}`); }
    else { fail++; console.log(`FAIL  ${name}  期望: ${needle}`); }
}
console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail === 0 ? 0 : 1);
