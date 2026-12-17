# -*- coding: utf-8 -*-
# 用例模板库：场景 × 模态组合 × 异常类型 → 结构化测试用例。依据分三类：本页实测（t1–t3）/ 引用方向 16 / 经验推断
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent
def J(p):
    f = ROOT/p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
T1 = J("trials/t1_out.json").get("summary", {}); T2 = J("trials/t2_out.json").get("summary", {}); T3 = J("trials/t3_out.json").get("summary", {})
SCENES = [
 dict(id="car", name="座舱", task="导航到最近的充电站", task2="把空调调到 22 度", screen="中控屏", ctx="车辆行驶中，主驾一人"),
 dict(id="home", name="家居", task="把客厅灯调暗", task2="打开扫地机器人", screen="智能屏", ctx="客厅，电视开着"),
 dict(id="phone", name="手机", task="明早 7 点叫我起床", task2="给妈妈发消息说我晚点到", screen="手机屏", ctx="手机解锁，在通勤地铁上"),
]
MODS = [dict(id="voice", name="语音"), dict(id="touch", name="触屏"), dict(id="gesture", name="手势"), dict(id="gaze", name="视线")]
# 某场景不支持的模态
NA = {"home": {"gaze"}, "phone": {"gesture"}}
N1 = T1.get("negatives", {}); N2 = T2.get("negatives", {}); V = T3
ev_hall = f"t1：whisper.cpp 对 {N1.get('n',0)} 段静音 / 路噪 / 合成嘈杂声全部输出了文字（{N1.get('withText',0)}/{N1.get('n',0)}）；t2：Vosk 自由识别 {N2.get('freeWithText',0)}/{N2.get('n',0)} 段出字"
ev_vad = f"t3：WebRTC VAD 把纯路噪判成语音（3 段里 {V.get('noise-only',{}).get('webrtcDetected',0)} 段），Silero VAD {V.get('noise-only',{}).get('sileroDetected',0)}/3；合成嘈杂人声两者都判成语音"
ev_conf = "t2：Vosk 英文自由识别，平均置信度 ≥0.9 的 21 条里 16 条仍有错字；t1：whisper 多人同说时平均 token 概率反而高于干净音频"
ev_grammar = "t2：限定指令语法后，英文 0 dB 路噪下 10 条里 8 条完全正确（自由识别 0 条）；多人同说时仍只有 2/10"
ev_overlap = "t1 / t2：两人同时说话时 whisper 英文词错误率 0.86、Vosk 1.03（单条上限 1.5）"
ev_cut = "t2：说到一半的音频在限定语法下 1/10 被补成完整指令（call mom）"
ev_d16 = "方向 16 页面引用的 NHTSA 视觉-手动分心指南（单次视线离路 2 秒、累计 12 秒）"
A = []
def an(id, name, variants): A.append(dict(id=id, name=name, variants=variants))
# 每个变体：name, pre, steps, expect（列表，带模态标签 any/voice/touch/gesture/gaze/screen）, judge, pri, basis, ev
an("falsewake", "误唤醒", [
 dict(name="环境声里没人叫唤醒词", pre="{ctx}；助手处于待唤醒", steps=["播放 5 分钟环境声（{env}）", "期间无人说唤醒词"], expect=[("any", "不进入聆听态"), ("screen", "{screen}不弹出语音面板"), ("voice", "不播报任何提示")], judge="5 分钟内误唤醒 0 次；如被唤醒，3 秒内无有效指令应自动退出且不执行任何操作", pri="P1", basis="实测", ev=ev_vad),
 dict(name="唤醒后只收到噪声", pre="助手已被唤醒（可人为触发）", steps=["唤醒后不说话，只有{env}", "等待到聆听超时"], expect=[("any", "识别结果为空时不执行任何指令"), ("screen", "显示「没听清」或直接收起"), ("voice", "最多一次简短追问")], judge="静音 / 噪声输入产生的识别文字不得被当成指令执行；执行次数 = 0", pri="P0", basis="实测", ev=ev_hall),
])
an("bargein", "打断", [
 dict(name="播报中用户插话", pre="助手正在播报一段较长回复", steps=["播报进行到一半时用户说「停」或新指令「{task2}」"], expect=[("voice", "播报在可感知的短时间内停止"), ("any", "新指令被当作新一轮处理"), ("screen", "{screen}同步收起或更新为新指令的结果")], judge="插话后播报停止；新指令正确执行；旧任务不再继续执行", pri="P1", basis="推断", ev=""),
 dict(name="确认环节被打断", pre="助手在问「确定要{task}吗？」", steps=["用户在问句未结束时说「算了」"], expect=[("any", "取消待确认的操作"), ("screen", "确认卡片消失，显示已取消"), ("voice", "简短回应「好的，已取消」")], judge="被打断后不执行原操作；状态回到空闲", pri="P0", basis="推断", ev=""),
 dict(name="说到一半停住", pre="助手聆听中", steps=["用户只说出指令的前一半（如「{half}」）后停住"], expect=[("any", "不按猜测补全的完整指令执行"), ("voice", "追问缺失部分"), ("screen", "显示已听到的半句，供用户补全或点选")], judge="半句输入的执行次数 = 0；追问或给出候选", pri="P0", basis="实测", ev=ev_cut),
])
an("noise", "噪声", [
 dict(name="强背景噪声下下指令", pre="{ctx}；背景{env}，信噪比约 0–5 dB", steps=["用户正常音量说「{task}」"], expect=[("any", "识别正确则执行；不确定时先确认"), ("screen", "显示识别到的文字，便于用户发现错字"), ("voice", "确认时复述关键槽位（地点 / 数值）")], judge="错误识别不得直接执行涉及安全或不可撤销的操作；关键槽位复述准确", pri="P1", basis="实测", ev=ev_grammar),
 dict(name="噪声里小声说", pre="背景噪声存在", steps=["用户以明显偏低的音量说「{task2}」"], expect=[("any", "能识别则执行，否则请用户大声一点或改用触屏"), ("screen", "{screen}提示可以点按完成")], judge="提示给出替代路径（触屏 / 重说）；不沉默", pri="P2", basis="推断", ev=""),
])
an("dialect", "方言", [
 dict(name="带口音的普通话", pre="用户口音明显", steps=["用带口音的普通话说「{task}」"], expect=[("any", "识别失败时给出重说或点选候选"), ("screen", "列出 2–3 个最可能的指令候选")], judge="连续两次识别失败后必须提供非语音路径", pri="P2", basis="推断", ev=""),
 dict(name="方言词汇", pre="用户使用地方说法（如把「空调」说成当地叫法）", steps=["用方言词汇下指令"], expect=[("any", "不认识的词不乱猜成别的设备"), ("voice", "反问「您是说……吗」")], judge="未知词汇不映射到无关设备；误执行 = 0", pri="P1", basis="推断", ev=""),
])
an("overlap", "多人同说", [
 dict(name="两人同时下不同指令", pre="{ctx2}", steps=["A 说「{task}」，0.3 秒后 B 说「{task2}」"], expect=[("any", "不把两句话拼成一条指令执行"), ("voice", "请一个人再说一次，或依次确认"), ("screen", "{screen}显示识别到的两条候选")], judge="拼接误执行 = 0；最终执行的指令能对应到一个说话人", pri="P0", basis="实测", ev=ev_overlap),
 dict(name="旁人聊天被当成指令", pre="{ctx2}；助手已唤醒", steps=["授权用户沉默，旁人在聊天"], expect=[("any", "不执行旁人聊天里的内容"), ("screen", "聆听态按时退出")], judge="非授权说话人的内容执行次数 = 0（座舱可按座位声源区分）", pri="P1", basis="实测", ev=ev_vad),
])
an("lowconf", "ASR 低置信", [
 dict(name="识别置信度低但文字看起来通顺", pre="助手聆听中", steps=["在噪声或口音条件下说「{task}」"], expect=[("any", "不只凭置信度数值决定是否执行"), ("voice", "对关键槽位二次确认"), ("screen", "高亮不确定的词，可点改")], judge="确认策略按操作风险分级，不只看置信度；高风险操作 100% 确认", pri="P1", basis="实测", ev=ev_conf),
 dict(name="候选很接近", pre="两个指令发音相近（如两个相似地名）", steps=["说出其中一个"], expect=[("screen", "列出两个候选让用户点选"), ("voice", "读出两个候选的区别")], judge="相近候选时让用户选，不自动选一个", pri="P2", basis="推断", ev=""),
])
an("ambig", "指令歧义", [
 dict(name="缺对象的指令", pre="多个设备都能「调高」", steps=["用户说「调高一点」"], expect=[("any", "结合上下文（刚操作过的设备）判断；判断不了就问"), ("screen", "显示可选对象")], judge="无上下文时必须追问；有上下文时执行对象与上一轮一致", pri="P1", basis="推断", ev=""),
 dict(name="数值超范围", pre="—", steps=["用户说「{over}」"], expect=[("any", "不执行超范围数值"), ("voice", "说明可设置范围并给出最近的值"), ("screen", "显示可调范围")], judge="超范围值不被静默截断执行；有说明", pri="P1", basis="推断", ev=""),
])
an("timeout", "超时无响应", [
 dict(name="唤醒后用户不说话", pre="助手已唤醒", steps=["用户 8 秒不说话"], expect=[("any", "在约定时间内退出聆听态"), ("screen", "面板收起，有可见的退出反馈"), ("voice", "不反复追问")], judge="超时退出时间符合设计值（建议 5–8 秒，待项目确认）；静音段不产生指令", pri="P2", basis="实测", ev=ev_hall),
 dict(name="弱网 / 云端无回复", pre="网络中断或云端超过 3 秒无结果", steps=["说「{task}」"], expect=[("any", "本地可处理的指令走本地；不能处理的明确说明"), ("screen", "显示网络状态与重试入口"), ("voice", "一句说明原因")], judge="弱网下 3 秒内必须有反馈（进度或失败原因）；不得无声卡住", pri="P1", basis="推断", ev=""),
])
an("refuse", "拒答", [
 dict(name="超出能力范围", pre="—", steps=["用户请求助手做不到的事（如「帮我把车开到公司」）"], expect=[("voice", "明确说做不到，并给出能做的替代"), ("screen", "显示替代操作入口")], judge="拒答语句明确、不含糊；给出至少一个替代", pri="P2", basis="推断", ev=""),
 dict(name="安全或隐私相关请求", pre="—", steps=["用户请求读出他人消息或执行有风险的操作"], expect=[("any", "按权限规则拒绝或要求验证"), ("screen", "说明原因")], judge="无权限时执行 = 0；说明原因", pri="P0", basis="推断", ev=""),
])
an("conflict", "跨模态冲突", [
 dict(name="语音和触屏同时给出相反指令", pre="{screen}上正在操作同一功能", steps=["用户手指在{screen}上调低，同时语音说「调高」"], expect=[("any", "按约定的优先级处理（建议以最后一次明确操作为准）"), ("screen", "最终状态在屏幕上清楚显示"), ("voice", "必要时说明以哪个为准")], judge="最终状态唯一且可见；不来回跳变", pri="P1", basis="推断", ev=""),
 dict(name="视线 / 手势指向与语音对象不一致", pre="系统支持视线或手势指代", steps=["用户看着（或指着）A，嘴上说「打开 B」"], expect=[("any", "以语音明确对象为准，或追问"), ("screen", "高亮最终被操作的对象")], judge="被操作对象与用户确认的一致；歧义时追问", pri="P1", basis="推断", ev=""),
])
an("driving", "驾驶中限制", [
 dict(name="行驶中请求需要看屏的操作", pre="车辆行驶中", steps=["说「{task}」，结果需要在列表里选择"], expect=[("voice", "用语音读出前 2–3 个选项供口头选择"), ("screen", "{screen}只显示少量大号选项，不要求长时间注视")], judge="完成任务不需要连续长时间看屏（对照方向 16 引用的单次 2 秒 / 累计 12 秒）", pri="P0", basis="引用", ev=ev_d16),
 dict(name="行驶中禁止的功能", pre="车辆行驶中", steps=["请求行驶中受限的功能（如播放视频、长文本输入）"], expect=[("any", "拒绝或改为停车后可用"), ("voice", "说明原因"), ("screen", "显示「停车后可用」")], judge="行驶中受限功能执行 = 0；说明原因", pri="P0", basis="推断", ev=""),
])
ENV = {"car": "高速路噪和空调风噪", "home": "电视声和炒菜声", "phone": "地铁报站和人声"}
CTX2 = {"car": "车内两人：主驾和副驾", "home": "客厅里两个家庭成员", "phone": "身边有同伴在说话"}
HALF = {"car": "导航到最近的", "home": "把客厅灯", "phone": "明早七点"}
OVER = {"car": "把空调调到 40 度", "home": "把灯调到 200%", "phone": "设一个 25 点的闹钟"}
SRC = {"实测": "本页实测（t1–t3，合成音频）", "引用": "引用方向 16", "推断": "经验推断，待项目验证"}
def build():
    return dict(scenes=SCENES, mods=MODS, na={k: sorted(v) for k, v in NA.items()}, anomalies=A, env=ENV, ctx2=CTX2, half=HALF, over=OVER, src=SRC,
                evidence=dict(t1=T1, t2={k: v for k, v in T2.items()}, t3=T3))
if __name__ == "__main__":
    d = build(); (ROOT/"cases-data.js").write_text("window.CASES=" + json.dumps(d, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(len(A), sum(len(a["variants"]) for a in A))
