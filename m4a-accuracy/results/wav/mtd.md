# MTD against Qwen3-ASR (31 clips, 3 rounds each)

Machine: MacBookPro18,4 (Apple M1 Max, 32 GB, macOS 27.2.1), 2026-12-05. Runtime: /Applications/Voxt.app/Contents/Resources/omni.

## MTD

Error rate (Chinese characters, English words; fillers and punctuation aside), every round scored:

| clips | n | tokens | error rate |
| --- | --- | --- | --- |
| zh-filler | 5 | 354 | 1.7% |
| zh-plain | 1 | 69 | 0.0% |
| en | 5 | 216 | 1.4% |
| mix | 4 | 210 | 2.9% |
| dict | 5 | 177 | 5.1% |
| dict2 | 9 | 342 | 11.4% |
| long | 2 | 1470 | 3.3% |
| all | 31 | 2838 | 3.9% |

By clip, the error rate, the Final's median and the first round's transcript (long ones: their first 60 characters):

| clip | error | Final | transcript |
| --- | --- | --- | --- |
| zh-filler-1 | 4.0% | 326 ms | 嗯，这个我们下周二呃不对，下周三下午三点开个会，讨论一下预算。 |
| zh-filler-2 | 0.0% | 338 ms | 帮我订一张明天去上海的机票。呃，不是上海，是杭州，呃，上午的航班。 |
| zh-filler-3 | 0.0% | 363 ms | 就是说这个方案呢，嗯我觉得还是要再改一下，先把成本算清楚。 |
| zh-filler-4 | 4.8% | 367 ms | 那个报告的话，嗯，周五之前发给我就行。哦不对，周四之前。 |
| zh-filler-5 | 0.0% | 330 ms | 我刚才说的数字是三百，三百五十个用户，然后然后下个月再看。 |
| zh-plain-1 | 0.0% | 292 ms | 今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。 |
| en-1 | 0.0% | 332 ms | So, um, the first thing is we need to update the docs and uh then we should fix the login bug. |
| en-2 | 0.0% | 285 ms | Let's ship the release on Friday. No wait, on Thursday morning. |
| en-3 | 7.7% | 315 ms | Please remind me to call the dentist tomorrow at 9:00 in the morning. |
| en-4 | 0.0% | 341 ms | The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. |
| en-5 | 0.0% | 352 ms | I think, you know, we should probably move the meeting to next week. |
| mix-1 | 10.0% | 307 ms | 今天下午我们 review 一下这个 P R，然后把那个 bug 修掉。 |
| mix-2 | 0.0% | 288 ms | 这个 feature 的 deadline 是下周一，记得更新一下 roadmap。 |
| mix-3 | 0.0% | 329 ms | 我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 Scale out。 |
| mix-4 | 0.0% | 310 ms | 帮我 schedule 一个 meeting，嗯，跟 design team 过一下新的 UI。 |
| dict-1 | 0.0% | 298 ms | VoxtNew的新版本用MLX在本地跑语音模型。 |
| dict-2 | 0.0% | 282 ms | 我们把 AudioSmith 和 Pixcall 的界面统一一下。 |
| dict-3 | 0.0% | 279 ms | Please open the ActNow dashboard and check the Silero settings. |
| dict-4 | 14.3% | 285 ms | 用 SGLang 注输新的模型再接到 VoxtNew 里面。 |
| dict-5 | 12.5% | 287 ms | or Auralink and VoxtNew share the same prompt composer? |
| dict2-1 | 0.0% | 311 ms | 这个 Voxt要有它自己的发版标识，避免被其他的发版影响到。 |
| dict2-2 | 13.3% | 295 ms | 最后把这个改动合并进 SGLang 的奥密仓库。 |
| dict2-3 | 50.0% | 251 ms | 我们用阿米。 |
| dict2-4 | 11.1% | 289 ms | 明天下午请陈哲和韩玉一起过一下设计稿。 |
| dict2-5 | 30.8% | 282 ms | VoxtNew, MLX, AudioSmith这三个项目都要更新。 |
| dict2-6 | 25.0% | 317 ms | 我说三个词: VoxtNew, MLX, SGLang. |
| dict2-7 | 11.1% | 371 ms | We moved the Dikta engine to MyGo last week. |
| dict2-8 | 0.0% | 292 ms | 周芷若说欧阳明远下周回来 |
| dict2-9 | 0.0% | 360 ms | 这个文本处理还是很拉的。 |
| long-zh | 4.0% | 3094 ms | 嗯，这个，我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。今天下午我们review一下这个PR，然后把那个bug… |
| long-all | 2.5% | 3052 ms | So, um, the first thing is, we need to update the docs and, … |


Dictionary terms written exactly: 23 of 26 with the dictionary, 3 without.

| clip | terms | with the dictionary | without |
| --- | --- | --- | --- |
| dict-1 | VoxtNew, MLX | VoxtNew的新版本用MLX在本地跑语音模型。 | vox ten u 的新版本用 M L X 在本地跑语音模型。 |
| dict-2 | AudioSmith, Pixcall | 我们把 AudioSmith 和 Pixcall 的界面统一一下。 | 我们把 audio smith 和 pixcore 的界面统一一下。 |
| dict-3 | ActNow, Silero | Please open the ActNow dashboard and check the Silero settings. | Please open the Act Now dashboard and check the Siloro settings. |
| dict-4 | SGLang, VoxtNew | 用 SGLang 注属新的模型再接到 VoxtNew 里面。 | 用 s g long 注输新的模型再接到 vox new 里面。 |
| dict-5 | Auralink, VoxtNew | Or Auralink and VoxtNew share the same prompt composer? | or link and voxnu share the same prompt composer? |
| dict2-1 | Voxt | 这个 Voxt 要有它自己的发版标识，避免被其他的发版影响到。 | 这个 vox 要有它自己的发板标识，避免被其他的发板影响到。 |
| dict2-2 | SGLang, Omni | 最后把这个改动合并进 SGLang 的 Omni 仓库。 | 最后把这个改动合并进 S G lang 的奥米仓库。 |
| dict2-3 | Omni | 我们用 Omni。 | 我们用 army。 |
| dict2-4 | 陈喆, 韩煜 | 明天下午请陈喆和韩煜一起过一下设计稿。 | 明天下午请陈哲和韩玉一起过一下设计稿。 |
| dict2-5 | Voxt, Omni, SGLang | VoxtNew, MLX, AudioSmith这三个项目都要更新。 | vict, omni 和 s g lang 这三个项目都要更新。 |
| dict2-6 | Voxt, Omni, SGLang | 我说三个词: VoxtNew, MLX, SGLang. | 我说三个词: voxed, omni, s g, lang. |
| dict2-7 | Dicta, MyGo | We moved the Dicta engine to MyGo last week. | We moved the dicta engine to MyGo last week. |
| dict2-8 | 周芷若, 欧阳明远 | 周芷若说欧阳明远下周回来 | 周芷若说欧阳明远下周回来。 |
| dict2-9 |  | 这个文本处理还是很拉的。 | 这个文本处理还是很拉的，嗯。 |

## qwen3-1.7B-8bit+dflash

Error rate (Chinese characters, English words; fillers and punctuation aside), every round scored:

| clips | n | tokens | error rate |
| --- | --- | --- | --- |
| zh-filler | 5 | 354 | 1.7% |
| zh-plain | 1 | 69 | 0.0% |
| en | 5 | 216 | 0.0% |
| mix | 4 | 210 | 2.9% |
| dict | 5 | 177 | 11.9% |
| dict2 | 9 | 342 | 6.1% |
| long | 2 | 1470 | 2.2% |
| all | 31 | 2838 | 3.1% |

By clip, the error rate, the Final's median and the first round's transcript (long ones: their first 60 characters):

| clip | error | Final | transcript |
| --- | --- | --- | --- |
| zh-filler-1 | 0.0% | 245 ms | 嗯，那个，我们下周二，呃，不对，下周三下午三点开个会，讨论一下预算。 |
| zh-filler-2 | 4.0% | 237 ms | 帮我订一张明天去上海的机票，不，不是上海，是杭州。呃，上午的航班。 |
| zh-filler-3 | 0.0% | 216 ms | 就是说，这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。 |
| zh-filler-4 | 4.8% | 194 ms | 那个报告的话，嗯，周五之前发给我就行。哦，不对，周四之前。 |
| zh-filler-5 | 0.0% | 200 ms | 我刚才说的数字是三百，三百五十个用户，然后，然后下个月再看。 |
| zh-plain-1 | 0.0% | 160 ms | 今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。 |
| en-1 | 0.0% | 242 ms | So, um, the first thing is we need to update the docs, and uh, then we should fix the login bug. |
| en-2 | 0.0% | 159 ms | Let's ship the release on Friday. No, wait, on Thursday morning. |
| en-3 | 0.0% | 172 ms | Please remind me to call the dentist tomorrow at nine in the morning. |
| en-4 | 0.0% | 189 ms | The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. |
| en-5 | 0.0% | 172 ms | I think you know we should probably move the meeting to next week. |
| mix-1 | 10.0% | 192 ms | 今天下午，我们 review 一下这个 P R，然后把那个 bug 修掉。 |
| mix-2 | 0.0% | 156 ms | 这个 feature 的 deadline 是下周一，记得更新一下 roadmap。 |
| mix-3 | 0.0% | 290 ms | 我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out。 |
| mix-4 | 0.0% | 214 ms | 帮我 schedule 一个 meeting，嗯，跟 design team 过一下新的 UI。 |
| dict-1 | 0.0% | 194 ms | VoxtNew的新版本用MLX在本地跑语音模型。 |
| dict-2 | 0.0% | 207 ms | 我们把 AudioSmith 和 Pixcall 的界面统一一下。 |
| dict-3 | 20.0% | 181 ms | Please open the Act Now dashboard and check the Silero settings. |
| dict-4 | 14.3% | 243 ms | 用 SGLang 注入新的模型，再接到 VoxtNew 里面。 |
| dict-5 | 37.5% | 184 ms | Or Link and VoxNew share the same prompt composer. |
| dict2-1 | 4.2% | 206 ms | 这个 Vox 要有它自己的发版标识，避免被其他的发版影响到。 |
| dict2-2 | 13.3% | 219 ms | 最后，把这个改动合并进 SGLang 的奥米仓库。 |
| dict2-3 | 50.0% | 123 ms | 我们用阿米。 |
| dict2-4 | 11.1% | 153 ms | 明天下午，请陈哲和韩玉一起过一下设计稿。 |
| dict2-5 | 0.0% | 242 ms | Voxt Omni 和 SGLang 这三个项目都要更新。 |
| dict2-6 | 0.0% | 282 ms | 我说三个词：Voxt, Omni, SGLang。 |
| dict2-7 | 0.0% | 171 ms | We moved the Dicta engine to MyGo last week. |
| dict2-8 | 0.0% | 135 ms | 周芷若说：“欧阳明远下周回来。” |
| dict2-9 | 0.0% | 171 ms | 这个文本处理还是很拉的，嗯。 |
| long-zh | 1.6% | 2464 ms | 嗯，那个我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。今天下午我们 review 一下这个 PR，然后把那个 … |
| long-all | 2.9% | 2660 ms | So, um, the first thing is we need to update the docs, and u… |


Dictionary terms written exactly: 24 of 26 with the dictionary, 8 without.

| clip | terms | with the dictionary | without |
| --- | --- | --- | --- |
| dict-1 | VoxtNew, MLX | VoxtNew的新版本用MLX在本地跑语音模型。 | Vox Tunew的新版本用MLX在本地跑语音模型。 |
| dict-2 | AudioSmith, Pixcall | 我们把 AudioSmith 和 Pixcall 的界面统一一下。 | 我们把 AudioSmith 和 Pixcall 的界面统一一下。 |
| dict-3 | ActNow, Silero | Please open the Act Now dashboard and check the Silero settings. | Please open the Act Now dashboard and check the Silero settings. |
| dict-4 | SGLang, VoxtNew | 用 SGLang 注入新的模型，再接到 VoxtNew 里面。 | 用 S G Long 注入新的模型，再接到 Vox New 里面。 |
| dict-5 | Auralink, VoxtNew | Or Link and VoxtNew share the same prompt composer. | Or Link and Voxnu share the same prompt composer. |
| dict2-1 | Voxt | 这个 Voxt 要有它自己的发版标识，避免被其他的发版影响到。 | 这个vox要有它自己的发版标识，避免被其他的发版影响到。 |
| dict2-2 | SGLang, Omni | 最后把这个改动合并进 SGLang 的 Omni 仓库。 | 最后，把这个改动合并进 S G Lang 的奥米仓库。 |
| dict2-3 | Omni | 我们用 Omni。 | 我们用阿米。 |
| dict2-4 | 陈喆, 韩煜 | 明天下午，请陈喆和韩煜一起过一下设计稿。 | 明天下午，请陈哲和韩愈一起过一下设计稿。 |
| dict2-5 | Voxt, Omni, SGLang | Voxt Omni 和 SGLang 这三个项目都要更新。 | Vact Omni和Sg Long这三个项目都要更新。 |
| dict2-6 | Voxt, Omni, SGLang | 我说三个词：Voxt, Omni, SGLang。 | 我说三个词：voxed，omni，s g long。 |
| dict2-7 | Dicta, MyGo | We moved the Dicta engine to MyGo last week. | We moved the dicta engine to MyGo last week. |
| dict2-8 | 周芷若, 欧阳明远 | 周芷若说：“欧阳明远下周回来。” | 周芷若说：“欧阳明远下周回来。” |
| dict2-9 |  | 这个文本处理还是很拉的，嗯。 | 这个文本处理还是很拉的，嗯。 |

## Times

Each request's time is the median of 3 repeats; the load average is the range of the 1-minute average read before every request (sysctl vm.loadavg). The peak footprint is the server process's largest physical footprint over the whole run (poll every 0.5 s), the weights included.

| config | first Final (cold) | warm Final median | warm Final max | long Final | real-time factor | peak footprint | load average |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MTD | 2258 ms | 310 ms of 29 clips (5.8 s audio on average) | 371 ms | 3094 ms | 0.053 | 1.89 GB | 9.16–10.59 |
| qwen3-1.7B-8bit+dflash | 3001 ms | 194 ms of 29 clips (5.8 s audio on average) | 290 ms | 2660 ms | 0.033 | 3.23 GB | 8.93–12.43 |

## The draft's texts

Not measured (one of the MTD rows was skipped).
