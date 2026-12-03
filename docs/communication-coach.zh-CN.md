# 沟通复盘教练

[English](communication-coach.md) · [Skill入口](../skills/communication-coach/SKILL.md) · [验证记录](../skills/communication-coach/evals/results/validation.json)

这是一个面向文字与已有转写的沟通复盘 Skill，可关注自己的表达、伴侣沟通或亲子互动。它保留有效互动，区分原话、体验和解释，允许用户纠正反馈，也允许没有问题、不制定行动计划。

## 安装与使用

```bash
npx skills add EdwardOptimization/interesting-agent-skills --skill communication-coach
```

也可将完整的 `skills/communication-coach` 目录复制到宿主配置的 Skill 目录。辅助脚本仅依赖 Python 3.10+ 标准库；模型由宿主提供，包里没有模型、密钥、转写服务或常驻进程。

调用示例：

```text
使用 $communication-coach 复盘下面的对话，我是A。
请用中文，保留原话，不需要制定行动计划。

A：我现在有点累，能明天再讨论旅行安排吗？
B：可以，明晚吃饭后行吗？
A：好，谢谢。
```

清晰文字可以直接复盘。需要核对文件结构时，再用辅助脚本：

```bash
python skills/communication-coach/scripts/knowledge.py topics
python skills/communication-coach/scripts/knowledge.py read --rule NVC-ch03-R02
python skills/communication-coach/scripts/report.py render \
  --input skills/communication-coach/assets/examples/conversation.json \
  --report skills/communication-coach/assets/examples/report.json \
  --language zh-CN
```

示例报告是预先编写的合成材料。脚本负责整理、核对、渲染，语义复盘由模型结合上下文完成。未知身份和时间保留未知；文字不足以判断音量、语气和实际抢话。

## 中文还是英文

只维护一个 Skill：英文入口和开发说明，中文知识卡，中文／英文报告模板。这三种语言相互独立：

| 用户提问 | 对话材料 | 默认输出 |
| --- | --- | --- |
| 中文 | 中文 | 中文分析，中文原话 |
| 英文 | 英文 | 英文分析，英文原话 |
| 中文 | 英文 | 中文分析，保留英文原话 |
| 任意语言，明确要求英文 | 中英混合 | 英文分析，各句原话保持原样 |

不需要先翻译整段对话。译文可能改变委婉、反讽和指代；“行”“随便”“fine”也不能单独证明同意或生气。如需译文，另外标为解释，不替代证据引文。

`--language` 只切换报告固定栏目，不能自动翻译模型写的观察和建议，默认仍为 `zh-CN`。生成英文文件时，模型先用英文写报告字段，再选 `--language en`。宿主模型必须能理解当前中文知识卡；英文入口不会自动消除模型的语言差异。[语言约定](../skills/communication-coach/references/language.md)说明了具体边界。

## 内容与验证

现有五个版本共55个正文篇章／主题、13个补充单元、150张候选卡和450个原创例子。按问题少量加载，保留所需背景、反例和出处定位。包中没有原书、提取正文、扫描图、CD、私人对话、录音或机器路径。

亲子“精华版”对应 *How to Be the Parent You Always Wanted to Be*，不是 *How to Talk So Kids Will Listen* 全本的缩写。书籍版本与限制见[来源说明](../skills/communication-coach/references/sources.md)。

```bash
python scripts/validate_skills.py
python skills/communication-coach/scripts/harness.py
```

程序检查与实际合成情景测试分别记录在[验证记录](../skills/communication-coach/evals/results/validation.json)。中英文成对情景只能检验所选行为，不能证明两种语言整体等效。引文存在也不能证明已同意、解释正确或建议有效，150张卡仍是候选知识。

音频转写、说话人分离、声纹、听音、实时监测及真实用户效果验证尚未实现。脚本不发网，但模型读到的文字会进入当前会话，不能据此宣传为端到端全本地。
