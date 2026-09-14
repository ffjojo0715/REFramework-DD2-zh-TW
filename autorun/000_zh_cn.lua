--[[
    REFramework 简体中文界面汉化器  (Lua 层)
    ------------------------------------------------------------------
    作用：把「脚本生成界面」里由第三方 Lua 模组画出的英文界面实时替换为中文。
    特点：
      * 不修改任何第三方模组的原文件，模组照常更新，汉化不丢
      * 词典缺失时自动回退英文，绝不会让界面变成空白
      * 与加载顺序无关（Lua 在调用时才查 imgui 表）
      * 可一键开关，可导出未翻译词条用于补全词典

    安装：把本文件与 zh_cn_dict.lua 一起放进 <游戏目录>/reframework/autorun/
    卸载：删除本文件即可
]]

local ZH = {
    VERSION = "1.0",
    ENABLED = true,          -- 总开关：改成 false 即完全停用汉化
    TRANSLATE_COMBO = true,  -- 是否翻译下拉框里的选项文本
    LOG_MISSING = true,      -- 记录未命中的英文，便于补全词典
}

-- ---------- 兼容层（Lua 5.4 / LuaJIT 都能跑） ----------
local pack = table.pack or function(...) return { n = select("#", ...), ... } end
local unpack_ = table.unpack or unpack

-- ---------- 载入词典 ----------
local DICT = {}
local dict_loaded = false
local dict_path_used = ""

local candidates = {
    "reframework/autorun/zh_cn_dict.lua",
    "./reframework/autorun/zh_cn_dict.lua",
    "..\\reframework\\autorun\\zh_cn_dict.lua",
}

for _, p in ipairs(candidates) do
    local f = io.open(p, "r")
    if f then
        f:close()
        local chunk, err = loadfile(p)
        if chunk then
            local ok, res = pcall(chunk)
            if ok and type(res) == "table" then
                DICT, dict_loaded, dict_path_used = res, true, p
                break
            end
        end
    end
end

if not dict_loaded then
    -- 词典缺失时不应该让界面崩掉，静默降级为不翻译
    ZH.ENABLED = false
end

-- ---------- 未命中记录 ----------
local missing = {}
local function note_missing(s)
    if not ZH.LOG_MISSING then return end
    if #s < 2 or #s > 48 then return end
    if not s:match("%a") then return end
    if s:match("^[%d%s%p]+$") then return end
    missing[s] = (missing[s] or 0) + 1
end

-- ---------- 翻译核心 ----------
local function tr(s)
    if not ZH.ENABLED then return s end
    if type(s) ~= "string" then return s end
    local v = DICT[s]
    if v ~= nil then return v end
    -- 内部名常带 _V2 / _V3 版本后缀，去掉再试一次
    local stripped = s:match("^(.+)_V%d+$")
    if stripped then
        v = DICT[stripped]
        if v ~= nil then return v end
    end
    -- 模组树标题常是 "模组名 v1.4" 的拼接串，只有前缀在词典里时才替换，
    -- 避免误伤任何不含版本号的字符串
    local name, ver = s:match("^(.+)%s+v(%d[%w%.%-%+]*)$")
    if name then
        v = DICT[name]
        if v ~= nil then return v .. " v" .. ver end
    end
    note_missing(s)
    return s
end

-- ---------- 包装 imgui 绘制函数 ----------
-- idx: 需要翻译的参数位置；tidx: 需要逐项翻译的 table 参数位置
local wrapped = {}
local function wrap(name, idx)
    if type(imgui) ~= "table" then return false end
    local orig = imgui[name]
    if type(orig) ~= "function" then return false end
    imgui[name] = function(...)
        if not ZH.ENABLED then return orig(...) end
        local args = pack(...)
        if args.n >= idx and args[idx] ~= nil then
            args[idx] = tr(args[idx])
        end
        return orig(unpack_(args, 1, args.n))
    end
    wrapped[name] = true
    return true
end

-- 文本类（第 1 个参数即显示文本）
for _, n in ipairs({
    "text", "text_colored", "text_disabled", "text_wrapped", "bullet_text",
    "label_text", "button", "small_button", "invisible_button", "arrow_button",
    "checkbox", "checkbox_flags", "radio_button", "selectable", "menu_item",
    "collapsing_header", "tree_node", "tree_node_ex", "tree_node_str",
    "begin_window", "begin_child_window", "begin_combo", "set_tooltip",
    "slider_float", "slider_int", "slider_float2", "slider_float3", "slider_float4",
    "slider_int2", "slider_int3", "slider_int4",
    "drag_float", "drag_int", "drag_float2", "drag_float3", "drag_int2",
    "input_text", "input_text_multiline", "input_int", "input_float",
    "input_int2", "input_int3", "input_float2", "input_float3",
    "color_edit3", "color_edit4", "color_picker3", "color_picker4",
    "table_setup_column", "progress_bar",
}) do
    wrap(n, 1)
end

-- 下拉框：除标签外，选项数组也要逐项翻译
if ZH.TRANSLATE_COMBO and type(imgui) == "table" and type(imgui.combo) == "function" then
    local orig_combo = imgui.combo
    local cache = setmetatable({}, { __mode = "k" })  -- 弱键缓存，避免每帧建表
    imgui.combo = function(label, selection, values, ...)
        if not ZH.ENABLED then return orig_combo(label, selection, values, ...) end
        label = tr(label)
        if type(values) == "table" then
            local c = cache[values]
            if not c then
                c = {}
                for i, v in ipairs(values) do c[i] = tr(v) end
                cache[values] = c
            end
            return orig_combo(label, selection, c, ...)
        end
        return orig_combo(label, selection, values, ...)
    end
    wrapped.combo = true
end

-- ---------- 对外接口 ----------
function ZH.set_enabled(v)
    ZH.ENABLED = v and dict_loaded or false
end

function ZH.translate(s) return tr(s) end

function ZH.export_missing()
    local out = {}
    for s, c in pairs(missing) do
        out[#out + 1] = string.format("%d\t%s", c, s)
    end
    if #out == 0 then return "没有记录到未翻译的条目" end
    table.sort(out, function(a, b)
        return tonumber(a:match("^(%d+)")) > tonumber(b:match("^(%d+)"))
    end)
    local path = "reframework/data/zh_cn_missing.txt"
    local f = io.open(path, "w")
    if not f then return "无法写入: " .. path end
    f:write("# 未翻译条目（出现次数<TAB>英文原文）\n")
    for _, line in ipairs(out) do f:write(line, "\n") end
    f:close()
    return string.format("已导出 %d 条到 %s", #out, path)
end

-- ---------- 菜单开关 ----------
if type(re) == "table" and type(re.on_draw_ui) == "function" then
    re.on_draw_ui(function()
        if imgui.tree_node and imgui.tree_node("中文界面汉化") then
            local count = 0
            for _ in pairs(DICT) do count = count + 1 end
            imgui.text("版本: " .. ZH.VERSION)
            if dict_loaded then
                imgui.text("词典: 已加载 " .. tostring(count) .. " 条")
            else
                imgui.text("词典: 未找到 zh_cn_dict.lua")
            end
            if not dict_loaded then
                imgui.text_colored("未找到词典文件，汉化已停用", 0xFF4444FF)
            end
            local changed, newval = imgui.checkbox("启用汉化", ZH.ENABLED)
            if changed then ZH.ENABLED = newval end

            if imgui.button("导出未翻译词条") then
                ZH.last_export = ZH.export_missing()
            end
            if ZH.last_export and imgui.tree_node("导出结果") then
                imgui.text(ZH.last_export)
                if imgui.tree_pop then imgui.tree_pop() end
            end
            if imgui.tree_pop then imgui.tree_pop() end
        end
    end)
end

-- ---------- 启动日志 ----------
local function log(msg)
    if type(re) == "table" and type(re.msg) == "function" then
        pcall(re.msg, "[zh_cn] " .. msg)
    end
end

if dict_loaded then
    local n = 0; for _ in pairs(DICT) do n = n + 1 end
    local w = 0; for _ in pairs(wrapped) do w = w + 1 end
    log(string.format("汉化已启用：词典 %d 条，已包装 %d 个绘制函数（%s）", n, w, dict_path_used))
else
    log("未找到 zh_cn_dict.lua，汉化未启用。请把它放到 reframework/autorun/ 下")
end

return ZH
