--[[
    REFramework 繁體中文界面漢化器 (Lua 層)
    ------------------------------------------------------------------
    作用：將「腳本生成介面」中由第三方 Lua 模組繪製的英文介面即時替換為繁體中文。
    特點：
      * 不修改任何第三方模組的原檔，模組照常更新，漢化不遺失
      * 詞典缺詞時自動回退英文，絕不會讓介面變成空白
      * 自動保留 ImGui 內部 ID（## / ###），避免按鈕與核取方塊衝突
      * 與載入順序無關（Lua 在呼叫時才查詢 imgui 表）
      * 可一鍵開關，可匯出未翻譯詞條用於補全詞典

    安裝：把本檔案放進 <遊戲目錄>/reframework/autorun/ 即可（詞典已內聯，單檔零依賴）
    卸載：刪除本檔案即可
]]

local ZH = {
    VERSION = "1.0-tw",
    ENABLED = true,          -- 總開關：改成 false 即完全停用漢化
    TRANSLATE_COMBO = true,  -- 是否翻譯下拉選單中的選項文字
    LOG_MISSING = true,      -- 記錄未命中的英文，方便日後補全詞典
}

-- ---------- 相容層（Lua 5.4 / LuaJIT 皆可運作） ----------
local pack = table.pack or function(...) return { n = select("#", ...), ... } end
local unpack_ = table.unpack or unpack

-- ---------- 詞典（gen_dict_tw.py 內聯生成，請勿手動編輯本段） ----------
__DICT_INLINE__

-- ---------- 未命中記錄 ----------
local missing = {}
local function note_missing(s)
    if not ZH.LOG_MISSING then return end
    if #s < 2 or #s > 48 then return end
    if not s:match("%a") then return end
    if s:match("^[%d%s%p]+$") then return end
    missing[s] = (missing[s] or 0) + 1
end

-- ---------- 翻譯核心 ----------
local function lookup(text)
    local v = DICT[text]
    if v ~= nil then return v end

    -- 內部名稱常帶 _V2 / _V3 版本後綴，去掉再試一次
    local stripped = text:match("^(.+)_V%d+$")
    if stripped then
        v = DICT[stripped]
        if v ~= nil then return v end
    end

    -- 模組樹標題常為 "模組名 v1.4" 的拼接字串，只有前綴在詞典中時才替換
    local name, ver = text:match("^(.+)%s+v(%d[%w%.%-%+]*)$")
    if name then
        v = DICT[name]
        if v ~= nil then return v .. " v" .. ver end
    end

    return nil
end

local function tr(s)
    if not ZH.ENABLED then return s end
    if type(s) ~= "string" then return s end

    local v = lookup(s)
    if v ~= nil then return v end

    -- 支援保留 ImGui 內部 ID（例如 "Enable##mymod" -> "啟用##mymod"）
    local label, id = s:match("^(.-)(##.*)$")
    if label and #label > 0 then
        v = lookup(label)
        if v ~= nil then return v .. id end
        note_missing(label)
        return s
    end

    note_missing(s)
    return s
end

-- ---------- 包裝 imgui 繪製函式 ----------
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

-- 文字類（第 1 個參數即顯示文字）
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

-- 下拉選單：除了標籤外，選項陣列也逐項翻譯
if ZH.TRANSLATE_COMBO and type(imgui) == "table" and type(imgui.combo) == "function" then
    local orig_combo = imgui.combo
    local cache = setmetatable({}, { __mode = "k" })  -- 弱鍵快取，避免每幀重建表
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

-- ---------- 對外介面 ----------
function ZH.set_enabled(v)
    ZH.ENABLED = v and dict_loaded or false
end

function ZH.translate(s) return tr(s) end

function ZH.export_missing()
    local out = {}
    for s, c in pairs(missing) do
        out[#out + 1] = string.format("%d\t%s", c, s)
    end
    if #out == 0 then return "沒有記錄到未翻譯的詞條" end
    table.sort(out, function(a, b)
        return tonumber(a:match("^(%d+)")) > tonumber(b:match("^(%d+)"))
    end)
    -- 注意：REFramework 會將 io.open 的路徑強制拼到 reframework/data/ 下
    local path = "zh_tw_missing.txt"
    local f = io.open(path, "w")
    if not f then return "無法寫入: reframework/data/" .. path end
    f:write("# 未翻譯詞條（出現次數<TAB>英文原文）\n")
    for _, line in ipairs(out) do f:write(line, "\n") end
    f:close()
    return string.format("已匯出 %d 條至 reframework/data/%s", #out, path)
end

-- ---------- 選單開關 ----------
if type(re) == "table" and type(re.on_draw_ui) == "function" then
    re.on_draw_ui(function()
        if imgui.tree_node and imgui.tree_node("繁體中文介面漢化") then
            local count = 0
            for _ in pairs(DICT) do count = count + 1 end
            imgui.text("版本: " .. ZH.VERSION)
            if dict_loaded then
                imgui.text("詞典: 已載入 " .. tostring(count) .. " 條")
            else
                imgui.text("詞典: 尚未載入")
            end
            if not dict_loaded then
                imgui.text_colored("詞典未載入，漢化已停用", 0xFF4444FF)
            end
            local changed, newval = imgui.checkbox("啟用漢化", ZH.ENABLED)
            if changed then ZH.ENABLED = newval end

            if imgui.button("匯出未翻譯詞條") then
                ZH.last_export = ZH.export_missing()
            end
            if ZH.last_export and imgui.tree_node("匯出結果") then
                imgui.text(ZH.last_export)
                if imgui.tree_pop then imgui.tree_pop() end
            end
            if imgui.tree_pop then imgui.tree_pop() end
        end
    end)
end

return ZH
