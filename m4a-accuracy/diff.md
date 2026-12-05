# Transcripts that changed after the M4A round trip

Each clip: the reference, the WAV's transcript and the M4A's, and the spans that differ. Rounds of one input gave the same text unless noted.
[diff.html](diff.html) shows the same with colors.

## Qwen3-ASR 1.7B + DFlash

### dict2-1: 4.2% → 0.0%

- Reference: 这个 Voxt 要有它自己的发版标识，避免被其他的发版影响到。
- WAV: 这个 Vox 要有它自己的发版标识，避免被其他的发版影响到。
- M4A: 这个Voxt要有它自己的发版标识，避免被其他的发版影响到。
- Changed: `Vox` → `Voxt`

### dict2-2: 13.3% → 13.3%

- Reference: 最后把这个改动合并进 SGLang 的 Omni 仓库。
- WAV: 最后，把这个改动合并进 SGLang 的奥米仓库。
- M4A: 最后把这个改动合并进 SGLang 的奥米仓库。
- Changed: `，` → `∅`

### dict2-6: 0.0% → 0.0%

- Reference: 我说三个词：Voxt，Omni，SGLang。
- WAV: 我说三个词：Voxt, Omni, SGLang。
- M4A: 我说三个词，Voxt, Omni, SGLang。
- Changed: `：` → `，`

### long-all: 2.9% → 3.4%

- Reference: So um, the first thing is we need to update the docs, and uh, then we should fix the login bug. 嗯，那个，我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。Let's ship the release on Friday, no wait, on Thursday morning. 今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。Please remind me to call the dentist tomorrow at nine in the morning. Please open the ActNow dashboard and check the Silero settings. 帮我订一张明天去上海的机票，呃，不是上海，是杭州，上午的航班。The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. Auralink and VoxtNew share the same prompt composer. 我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out。I think, you know, we should probably move the meeting to next week. 那个报告的话，嗯，周五之前发给我就行，啊不对，周四之前。VoxtNew 的新版本用 MLX 在本地跑语音模型。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。
- WAV: So, um, the first thing is we need to update the docs, and uh, then we should fix the login bug. 嗯，那个我们下周二，呃，不对，下周三下午三点开个会，讨论一下预算。 Let's ship the release on Friday. No, wait, on Thursday morning. 今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。 Please remind me to call the dentist tomorrow at nine in the morning. Please open the Act Now dashboard and check the Silero settings. 帮我订一张明天去上海的机票。呃，不是上海，是杭州，呃，上午的航班。 The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. Or Link and VoxNew share the same prompt composer. 我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out. I think, you know, we should probably move the meeting to next week. 那个报告的话，嗯，周五之前发给我就行。哦，不对，周四之前。 VoxNew 的新版本用 MLX 在本地跑语音模型。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。
- M4A: So, um, the first thing is we need to update the docs, and then we should fix the login bug. 嗯，那个，我们下周二，呃，不对，下周三下午三点开个会，讨论一下预算。 Let's ship the release on Friday. No, wait, on Thursday morning. 今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。 Please remind me to call the dentist tomorrow at nine in the morning. Please open the Act Now dashboard and check the Silero settings. 帮我订一张明天去上海的机票。不，不是上海，是杭州，呃，上午的航班。 The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. Or Link and VoxNew share the same prompt composer. 我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out. I think, you know, we should probably move the meeting to next week. 那个报告的话，嗯，周五之前发给我就行。哦，不对，周四之前。 VoxNew 的新版本用 MLX 在本地跑语音模型。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。
- Changed: `uh,` → `∅`; `∅` → `，`; `呃` → `不`

### long-zh: 1.6% → 1.6%

- Reference: 嗯，那个，我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。帮我订一张明天去上海的机票，呃，不是上海，是杭州，上午的航班。VoxtNew 的新版本用 MLX 在本地跑语音模型。就是说，这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。这个 feature 的 deadline 是下周一，记得更新一下 roadmap。那个报告的话，嗯，周五之前发给我就行，啊不对，周四之前。我们把 AudioSmith 和 Pixcall 的界面统一一下。我刚才说的数字是三百，呃，三百五十个用户，然后，然后下个月再看。我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。帮我 schedule 一个 meeting，嗯，跟 design team 过一下新的 UI。用 SGLang 部署新的模型，再接到 VoxtNew 里面。
- WAV: 嗯，那个我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。帮我订一张明天去上海的机票。不，不是上海，是杭州。呃，上午的航班。VoxtNew 的新版本用 MLX 在本地跑语音模型。就是说这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。这个 feature 的 deadline 是下周一，记得更新一下 roadmap。那个报告的话，嗯，周五之前发给我就行。哦不对，周四之前。我们把 AudioSmith 和 Pixcall 的界面统一一下。我刚才说的数字是三百，三百五十个用户，然后，然后下个月再看。我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。帮我 schedule 一个 meeting，嗯，跟 design team 过一下新的 UI。用 SGLang 注入新的模型，再接到 VoxtNew 里面。
- M4A: 嗯，那个我们下周二，呃不对，下周三下午三点开个会讨论一下预算。今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。帮我订一张明天去上海的机票。不，不是上海，是杭州。呃，上午的航班。VoxtNew 的新版本用 MLX 在本地跑语音模型。就是说这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。这个 feature 的 deadline 是下周一，记得更新一下 roadmap。那个报告的话，嗯，周五之前发给我就行。哦不对，周四之前。我们把 AudioSmith 和 Pixcall 的界面统一一下。我刚才说的数字是三百，三百五十个用户，然后然后下个月再看。我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。帮我 schedule 一个 meeting，嗯，跟 design team 过一下新的 UI。用 SGLang 注入新的模型，再接到 VoxtNew 里面。
- Changed: `，` → `∅`; `，` → `∅`

### mix-1: 10.0% → 10.0%

- Reference: 今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。
- WAV: 今天下午，我们 review 一下这个 P R，然后把那个 bug 修掉。
- M4A: 今天下午，我们review一下这个PR，然后把那个bug修掉。
- Changed: `P R` → `PR`

### zh-filler-2: 4.0% → 4.0%

- Reference: 帮我订一张明天去上海的机票，呃，不是上海，是杭州，上午的航班。
- WAV: 帮我订一张明天去上海的机票，不，不是上海，是杭州。呃，上午的航班。
- M4A: 帮我订一张明天去上海的机票，不不是上海，是杭州，呃，上午的航班。
- Changed: `，` → `∅`; `。` → `，`

### zh-filler-3: 0.0% → 0.0%

- Reference: 就是说，这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。
- WAV: 就是说，这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。
- M4A: 就是说这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。
- Changed: `，` → `∅`

23 clips identical, 8 changed.

## MOSS-Transcribe-Diarize

### dict-4: 14.3% → 14.3%

- Reference: 用 SGLang 部署新的模型，再接到 VoxtNew 里面。
- WAV: 用 SGLang 注输新的模型再接到 VoxtNew 里面。
- M4A: 用 SGLang 注属新的模型再接到 VoxtNew 里面。
- Changed: `输` → `属`

### dict-5: 12.5% → 12.5%

- Reference: Auralink and VoxtNew share the same prompt composer.
- WAV: or Auralink and VoxtNew share the same prompt composer?
- M4A: or Auralink and Voxtnew share the same prompt composer?
- Changed: `VoxtNew` → `Voxtnew`

### dict2-1: 0.0% → 8.3%

- Reference: 这个 Voxt 要有它自己的发版标识，避免被其他的发版影响到。
- WAV: 这个 Voxt要有它自己的发版标识，避免被其他的发版影响到。
- M4A: 这个 Voxt要有它自己的发板标识，避免被其他的发板影响到。
- Changed: `版` → `板`; `版` → `板`

### dict2-3: 50.0% → 50.0%

- Reference: 我们用 Omni。
- WAV: 我们用阿米。
- M4A: 我们用安妮。
- Changed: `阿米` → `安妮`

### dict2-8: 0.0% → 0.0%

- Reference: 周芷若说欧阳明远下周回来。
- WAV: 周芷若说欧阳明远下周回来
- M4A: 周芷若说欧阳明远下周回来。
- Changed: `∅` → `。`

### en-2: 0.0% → 9.1%

- Reference: Let's ship the release on Friday, no wait, on Thursday morning.
- WAV: Let's ship the release on Friday. No wait, on Thursday morning.
- M4A: Let's ship the release on Friday? No way, on Thursday morning!
- Changed: `Friday.` → `Friday?`; `wait` → `way`; `morning.` → `morning!`

### en-3: 7.7% → 0.0%

- Reference: Please remind me to call the dentist tomorrow at nine in the morning.
- WAV: Please remind me to call the dentist tomorrow at 9:00 in the morning.
- M4A: Please remind me to call the dentist tomorrow at nine in the morning.
- Changed: `9:00` → `nine`

### long-all: 2.5% → 2.9%

- Reference: So um, the first thing is we need to update the docs, and uh, then we should fix the login bug. 嗯，那个，我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。Let's ship the release on Friday, no wait, on Thursday morning. 今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。Please remind me to call the dentist tomorrow at nine in the morning. Please open the ActNow dashboard and check the Silero settings. 帮我订一张明天去上海的机票，呃，不是上海，是杭州，上午的航班。The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. Auralink and VoxtNew share the same prompt composer. 我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out。I think, you know, we should probably move the meeting to next week. 那个报告的话，嗯，周五之前发给我就行，啊不对，周四之前。VoxtNew 的新版本用 MLX 在本地跑语音模型。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。
- WAV: So, um, the first thing is, we need to update the docs and, uh, then we should fix the login bug.嗯，这个，我们下周二，呃，不对，下周三下午三点开个会，讨论一下预算。Let's ship the release on Friday. No wait, on Thursday morning.今天下午我们review一下这个PR，然后把那个bug修掉。Please remind me to call the dentist tomorrow at nine in the morning. Please open the ActNow dashboard and check the Silero settings.帮我订一张明天去上海的机票。不，不是上海，是杭州，呃，上午的航班。The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. Or Auralink and VoxtNew share the same prompt composer? 我们的服务用Kubernetes部署，CPU占用太高了，需要scale out。 I think, you know, we should probably move the meeting to next week. 那个报告的话，嗯，周五之前发给我就行。哦不对，周四之前。 VoxtNew的新版本用MLX在本地跑语音模型。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。
- M4A: So, um, the first thing is, we need to update the docs and, uh, then we should fix the login bug.嗯，这个，我们下周二，呃，不对，下周三下午三点开个会，讨论一下预算。Let's ship the release on Friday. No way, on Thursday morning.今天下午我们review一下这个PR，然后把那个bug修掉。Please remind me to call the dentist tomorrow at nine in the morning. Please open the ActNow dashboard and check the Silero settings.帮我订一张明天去上海的机票。不，不是上海，是杭州，呃，上午的航班。The quarterly revenue grew by twelve percent compared to last year, which is better than we expected. Or Auralink and VoxtNew share the same prompt composer? 我们的服务用Kubernetes部署，CPU占用太高了，需要scale out。 I think, you know, we should probably move the meeting to next week. 那个报告的话，嗯，周五之前发给我就行。哦不对，周四之前。 VoxtNew的新版本用MLX在本地跑语音模型。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。
- Changed: `wait` → `way`

### long-zh: 4.0% → 4.0%

- Reference: 嗯，那个，我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。今天下午我们 review 一下这个 PR，然后把那个 bug 修掉。帮我订一张明天去上海的机票，呃，不是上海，是杭州，上午的航班。VoxtNew 的新版本用 MLX 在本地跑语音模型。就是说，这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。这个 feature 的 deadline 是下周一，记得更新一下 roadmap。那个报告的话，嗯，周五之前发给我就行，啊不对，周四之前。我们把 AudioSmith 和 Pixcall 的界面统一一下。我刚才说的数字是三百，呃，三百五十个用户，然后，然后下个月再看。我们的服务用 Kubernetes 部署，CPU 占用太高了，需要 scale out。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。帮我 schedule 一个 meeting，嗯，跟 design team 过一下新的 UI。用 SGLang 部署新的模型，再接到 VoxtNew 里面。
- WAV: 嗯，这个，我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。今天下午我们review一下这个PR，然后把那个bug修掉。帮我订一张明天去上海的机票。不是上海，是杭州，呃，上午的航班。VoxtNew的新版本用MLX在本地跑语音模型。就是说，这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。这个feature的deadline是下周一，记得更新一下roadmap。那个报告的话，嗯，周五之前发给我就行，哦不对，周四之前。我们把AudioSmith和Pixcall的界面统一一下。我刚才说的数字是三百，三百五十个用户，然后，然后下个月再看。我们的服务用Kubernetes部署，CPU占用太高了，需要scale out。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。帮我schedule一个meeting，嗯，跟design team过一下新的UI。用SG-Long注塑新的模型，再接到VoxtNew里面。
- M4A: 嗯，这个，我们下周二，呃不对，下周三下午三点开个会，讨论一下预算。今天下午我们review一下这个PR，然后把那个bug修掉。帮我订一张明天去上海的机票。不是上海，是杭州，是上午的航班。VoxtNew的新版本用MLX在本地跑语音模型。就是说，这个方案呢，嗯，我觉得还是要再改一下，先把成本算清楚。这个feature的deadline是下周一，记得更新一下roadmap。那个报告的话，嗯，周五之前发给我就行，哦不对，周四之前。我们把AudioSmith和Pixcall的界面统一一下。我刚才说的数字是三百，三百五十个用户，然后，然后下个月再看。我们的服务用Kubernetes部署，CPU占用太高了，需要scale out。今天的天气很好，我们下午去公园散步，晚上一起吃饭吧。帮我schedule一个meeting，嗯，跟design team过一下新的UI。用SG-Lon注署新的模型，再接到VoxtNew里面。
- Changed: `呃，` → `是`; `Long` → `Lon`; `塑` → `署`

### zh-filler-4: 4.8% → 4.8%

- Reference: 那个报告的话，嗯，周五之前发给我就行，啊不对，周四之前。
- WAV: 那个报告的话，嗯，周五之前发给我就行。哦不对，周四之前。
- M4A: 那个报告的话，嗯，周五之前发给我就行，哦不对，周四之前。
- Changed: `。` → `，`

21 clips identical, 10 changed.
