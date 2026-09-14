// 校验 dist 下所有 Lua 文件的语法（Lua 5.3 与 5.1 各解析一次）
// 用法: NODE_PATH=<workspace>/node_modules node tools/test_lua_syntax.js
const fs = require('fs');
const path = require('path');
const luaparse = require('luaparse');

const DIST = path.join(__dirname, '..', 'dist', 'reframework');

function walk(dir, out = []) {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
        const p = path.join(dir, e.name);
        if (e.isDirectory()) walk(p, out);
        else if (e.name.endsWith('.lua')) out.push(p);
    }
    return out;
}

const files = walk(DIST);
if (files.length === 0) {
    console.log('没有找到 .lua 文件');
    process.exit(1);
}

let bad = 0;
for (const f of files) {
    const src = fs.readFileSync(f, 'utf8');
    for (const ver of ['5.3', '5.1']) {
        try {
            luaparse.parse(src, { luaVersion: ver, comments: false });
            console.log(`OK    [Lua ${ver}] ${path.relative(DIST, f)}  (${src.length} chars)`);
        } catch (e) {
            bad++;
            console.log(`FAIL  [Lua ${ver}] ${path.relative(DIST, f)}`);
            console.log('      line ' + (e.line || '?') + ': ' + e.message);
        }
    }
}
console.log(bad === 0 ? '\nALL PASS' : `\n${bad} failure(s)`);
process.exit(bad === 0 ? 0 : 1);
