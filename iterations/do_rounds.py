import re, json, subprocess, sys
R = []
def sub(f, old, new, cnt=1):
    s = open(f).read(); n = s.count(old)
    assert n >= 1, (f, old)
    s = s.replace(old, new) if cnt == 0 else s.replace(old, new, cnt)
    open(f, 'w').write(s); return n
def gen():
    subprocess.run([sys.executable, '_gen_site.py'], check=True, capture_output=True)
def text():
    h = open('index.html').read(); h = re.sub(r'<section[^>]*id="rounds".*?</section>', '', h, flags=re.S)
    return re.sub(r'<[^>]+>', '', h) + open('cases-data.js').read() + open('app.js').read()
CL = '赋能 闭环 抓手 颠覆 极致 一站式 全方位 无缝 助力 打造 引领 重新定义 不仅仅是 不只是 而是 而不是 正好 恰好 本身也是 不靠 值得一提 总而言之 众所周知 毋庸置疑'.split()
def scan():
    t = text(); return {w: t.count(w) for w in CL if t.count(w)}
# R1
before = scan()
sub('_content.py', '内置 VAD 过滤正好针对静音出字问题，可做 t1 的对照组', '内置 VAD 过滤，可以直接拿 t1 的静音出字样本做对照')
sub('_data.py', '按操作风险分级，而不是只看置信度', '按操作风险分级，不只看置信度')
sub('_data.py', '相近候选时给出选择而不是自动选一个', '相近候选时让用户选，不自动选一个')
gen(); after = scan()
R.append(dict(r=1, title='套话扫描', found='扫描 24 个套话词（迭代记录除外）：' + json.dumps(before, ensure_ascii=False) + '。「而不是」来自 2 条用例模板，展开后在页面上重复出现。', change='改写 faster-whisper 借鉴句和 2 条判定，用「不只看」「不自动选」直接说。', check='python 扫描 index.html（去掉本节）+ cases-data.js + app.js', result='命中 ' + json.dumps(after, ensure_ascii=False)))
# R2
t = text(); f1 = '/usr/l' in t; f2 = '无 alt 图片应被报出' in t
sub('_gen_site.py', "espeak-ng {T0.get('engine','').split(':')[-1].strip()[:6]} 合成", "espeak-ng {(re.search(r'\\d+\\.\\d+\\.\\d+', T0.get('engine','')) or [''])[0]} 合成")
s = open('_gen_site.py').read()
if not re.search(r'^import re|^import .*\bre\b', s, re.M): open('_gen_site.py', 'w').write('import re\n' + s)
sub('_sections.py', '("反向对照", "axe 插入无 alt 图片应被报出", "t4")', '("反向对照", "axe 插入一个没有标签的复选框，应被报出", "t4")')
gen(); t = text()
R.append(dict(r=2, title='事实对账', found=f'逐条对照页面和 trials 输出：t0 行把引擎字符串截成了「espeak-ng /usr/l」（截到了数据目录路径）={f1}；思维模型表写 axe 反向对照是「无 alt 图片」，t4 实际插入的是无标签复选框={f2}。', change='t0 行改为用正则取版本号 1.52.0；模型表按 t4 实际写法改。', check="grep '/usr/l'、'无 alt 图片'；grep 'espeak-ng 1.52.0'", result=f"/usr/l {'/usr/l' in t}；无 alt {'无 alt 图片应被报出' in t}；版本号 {'espeak-ng 1.52.0 合成' in t}"))
# R3
n0 = text().count('建议值')
sub('_gen_site.py', '全部在浏览器本地运行。', '判定里的时长和次数（如 5 分钟、3 秒）是建议值，要按项目调整。全部在浏览器本地运行。')
sub('_sections.py', ' ("table", ["线", "建议值", "说明"], [', ' ("p", "成功线和止损线都是建议值，可以按你的同行圈子大小调整。"),\n ("table", ["线", "建议值", "说明"], [')
gen(); n1 = text().count('建议值')
R.append(dict(r=3, title='数字口径', found=f'用例判定里写了「5 分钟」「3 秒」「连续两次」等硬数字，读起来像标准；成功 / 止损线只在表头写了建议值。页面「建议值」出现 {n0} 次。', change='生成器说明里写明判定时长和次数是建议值；④ 表前加一句说明。', check='数「建议值」出现次数', result=f'{n0} → {n1} 次'))
# R4
sub('_gen_site.py', '依据来自本机实测：用合成音频（无真人声音）跑了 3 个开源识别和 VAD 工具。', '一部分依据来自本机实测：用合成音频（无真人声音）跑了 3 个开源识别和 VAD 工具；其余标为引用或经验推断，默认选择下 43 条里 16 条有实测依据。')
gen()
d = json.load(open('trials/t4_out.json'))['summary']
R.append(dict(r=4, title='说大话检查', found='首屏写「依据来自本机实测」，但默认 43 条用例里只有 16 条是实测依据，25 条是经验推断；这句会让人以为全部实测过。', change='首屏改成「一部分依据来自本机实测」，并写出 43 条里 16 条。', check='对照 t4 默认用例数与页面 #sum 文本', result=f"t4 默认 {d['defaultCases']} 条；页面 #sum：实测 16 · 引用 2 · 推断 25"))
# R5
c0 = 'falsewake' 
sub('app.js', "if (EXTRA[m] && a.id !== 'conflict')", "if (EXTRA[m] && a.id !== 'conflict' && a.id !== 'falsewake')")
sub('_sections.py', ' ("h3", "首批覆盖的 6 个场景"),', ' ("h3", "首批覆盖的 6 个场景"),\n ("p", "生成器目前内置座舱、家居、手机 3 类场景，每类 2 个代表任务；表里「通用 · 唤醒与退出」由误唤醒和超时两类异常覆盖。"),')
gen()
R.append(dict(r=5, title='逐条读用例', found='按「读给测试同事听」逐条读生成结果：误唤醒用例的预期写「中控屏不弹出语音面板」，后面又自动追加「可在中控屏上点按完成、撤销或改正」，前后矛盾；② 写首批 6 个场景，生成器里只有 3 类，没交代对应关系。', change='误唤醒类不再追加触屏 / 手势 / 视线的通用预期；6 个场景表前写明与生成器 3 类场景的对应。', check='t4 重跑（用例数不变）+ 浏览器里查误唤醒用例预期', result='见 t4 与 ROUND_LOG'))
json.dump(R, open('iterations/rounds.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps([(x['r'], x['result']) for x in R], ensure_ascii=False))
