# APS-II retrospective · Madoka (kamadooma) · Adanson Chimera

Student retrospective for #48, "APS-II · December 15: student retrospectives and course contributions".

The English version comes first, and the Japanese original follows. Both were written with an AI agent and reviewed and corrected by me.

英語版のあとに、日本語の原文を載せています。どちらも AI エージェントと書き、私が読んで直したものです。

- [English](#english)
- [日本語](#日本語)

---

## English

### 0. Sources and their limits

This retrospective covers my work from 24 September to 11 December 2026. I used the Git history of my project repository (from 29 October), my picture diary and work notes, the records of my work with an AI agent (Claude Code), and my own memory.

The diary entries from 24 September to 22 October were written on 29 October from photos, so the build steps for those days are estimates. There are almost no work records for three events. These are the design talk with Grisha on 13 November, the mid-term review on 17 November, and the exhibition on 3 December. I did not review Grisha's own records, the class Slack, messages with the teachers, or the aps repository. A missing record does not mean that something did not happen. In particular, the help I got from classmates and teachers is mostly not in the records, so I wrote it from memory.

---

### 1. Summary

I built "Adanson Chimera", a surveillance robot with the eyes of eight animals on eight round LCDs (GC9A01). It is based on Sesame, the four-legged reference robot of the course. My aim was to exaggerate the feeling of being watched by a machine, and to turn the relation between watching and being watched into an experience.

I widened the body and 3D printed a lattice abdomen and an eye dome. One ESP32-S3 ran the eight leg joints and seven to eight LCDs at the same time. The robot can walk and strike poses from a smartphone. On 3 December I showed it at FabCafe.

I partly reached my first goal of putting many eyes on a robot. I am not a programmer, and I was moved that I could build a robot like this from scratch with electronics.

My biggest lesson was that building hardware is harder than making web content with AI alone. The AI often drew diagrams wrong, gave wrong wiring instructions, and forgot what we had said before. Following the AI's instructions could lead to fatal damage. In fact, one leg servo broke, and wiring mistakes also brought a risk of short circuits. The longest task was getting all eight displays to work, and it took many days. When I got stuck, Grisha and my classmates helped me through. I do not think I could have built this from zero with only the AI. A team and a community were essential.

The work moved in a loop. I made a plan, failed on the real robot, measured to find broken connections and narrow down the cause, and then made the design smaller or found a way around. The first plans were ambitious. They included a camera, eight eyes, and a screen that shows the world as the robot sees it. Each time I hit a limit of power, pins or signals, I made the scope smaller. In the end I had seven eyes, the legs, and control from a phone.

I think these five changes would help the next students most.

1. Show early what one S3 board can run, in terms of power and pins.
2. Create a place where students collect the faults they find and how they fixed them.
3. Give guidance on how far the joint range can be widened, and what to watch out for.
4. Teach in class how to check AI output when working with hardware.
5. Make the assembly guide explain the meaning of each wire, each part and each wire color.

---

### 2. Project and intentions

#### 2.1 What I wanted to make

My interest is in surveillance robots. I wanted to exaggerate the discomfort and creepiness of being looked at by many eyes and cameras. But I am not only interested in being watched. I am interested in the feelings that come up when we exchange gazes with a robot.

The plan changed during the work.

| When | Plan |
|---|---|
| 29 October | Eight eyes. A glasses-type DualEye display and six round LCDs, moving in pairs. Add a camera, a speaker and conversation later |
| 13 November | After talking with Grisha, all eight eyes blink on their own |
| 13 to 14 November | Each eye becomes the eye of a different animal. This became the chimera theme |
| 28 November to 3 December | Shown with seven eyes and phone control. The cat eye was rested |

#### 2.2 My own approach

- I widened the Sesame body by 30 mm side to side and 8 mm front to back, without changing the servo mounts.
- I 3D printed an organic lattice abdomen and an eye dome.
- I studied how each animal blinks (third eyelids, the lace-like membrane of a frog, the ring of scales of a chameleon) and recreated it.
- I kept a picture diary and work notes, and shared them with Grisha in a private repository.

#### 2.3 What I achieved

- On 29 October I checked and saved the direction of all eight leg joints. By 27 to 28 November the robot could stand, sit, walk and strike poses.
- On the night of 28 November all eight round LCDs showed eyes for the first time. For the exhibition I used seven to keep it stable.
- I made a control screen for phone and iPad. It shows the state of each eye and restarts screens automatically.
- On 3 December I showed the robot at FabCafe and published a website for the work.

#### 2.4 What I noticed at the exhibition

Few people scanned the QR code to see the website. But many people filmed the robot with its many eyes. A woman who talked to me while I was setting up posted her video on social media. When I handed over the phone remote, people made the robot dance and strike poses, and they looked like they were having fun. One person said, "It is a little scary. You should build a proper kill switch." Many people came to talk because of the bright round screens and the creepy look. Some were interested in the electronics themselves.

Some people were also interested in the shape of the abdomen and asked detailed questions about how I made it. This is related to my background as a 3D CG designer. Because I know CG, I could give the AI detailed instructions such as "I want this kind of abdomen shape" and adjust the design. With some 3D CG experience, you know how a given shape can be built. This makes it easy to give concrete references and detailed instructions, and to imagine the final shape. For someone who has worked in 3D CG, it was astonishing that AI can do almost every step from modeling to 3D printing.

If I show it again, I want to leave a phone for control at the venue, so that anyone can touch the phone in front of them and move the robot. Scanning a QR code and connecting your own phone is a hassle, and few people did it.

---

### 3. What worked

**The assembly guide and the course reference firmware.** I finished the 34-step guide on 29 October. I kept the safety features of the firmware (heartbeat, joint limits, a "verified" flag for each joint) until the end. They worked as a base for my extensions.

**Working with others.** When I got stuck, Grisha and my classmates (a small class of five) helped me through. Grisha bought the LCDs, remade the abdomen at half size, made the design decision to drive all eight eyes independently, made illustrations for my talk, and made the digital twin in Robot Atlas.

**Checking one thing at a time.** When the eight LCDs did not show anything, I changed one condition at a time and measured. There were four causes. These were weak pins, a floating reset wire, a broken trace on the carrier board, and too high a signal speed. Reading back the state of each LCD, checking each wire, measuring pin signals and keeping a log inside the S3 all helped. Once I got the hang of it, I could guess which pin was suspect and repair it myself.

**Testing several displays early.** It was good that I tested several displays many times from an early stage. But driving four displays and driving eight displays needed completely different structures. Four OLEDs worked on I2C, which needs few wires. Eight round LCDs needed SPI, where all displays share the data wires and a separate CS wire selects which display to send to. When you add more displays, you need to think carefully about a simple way to drive them. Once that wiring plan is ready, the wiring itself is not so hard.

Wire colors were also very important. To keep things tidy, it is best to follow the colors in the wiring plan. I fixed one color for each role and made a color cheat sheet.

**Where the AI clearly helped.** The AI was fast and useful for diagnostic programs, the eye simulation, color-coded wiring diagrams, the control screen, and organizing my diary and notes. It also replayed all 19 robot motions to check that the eye dome does not hit the legs.

**The review, and decisions before the show.** At the mid-term review on 17 November, my presentation was very simple. But I was steadily getting closer to my final goal. The review advised me to show my failures, so I decided not to hide failures in my talk or my records. Before the show, my priority was to keep the robot as it was and to show it in its best state. Any careless change could break something or make a display unstable. So at the end I stopped touching it and showed it in the most stable state I could.

---

### 4. What did not work

#### 4.1 AI mistakes and their effects

The AI drew diagrams wrong, gave wrong wiring instructions, and forgot what I had said before. Each time, I sometimes got stuck and felt "I can't do this". These were the main mistakes.

| Type | What happened | Effect |
|---|---|---|
| Wrong diagram | The S3 pin diagram was mirrored (10 and 13 November). I noticed by comparing it with the real board | Signal wires went into the wrong row and the LCDs showed nothing |
| Misreading photos | It said a reflection was "glowing red", and said a red wire was on 5V when nothing was there (13 November) | Wires were unplugged for no reason |
| A fix that made it worse | For the blue tint on the LCDs, it added a setting that swaps red and blue. The LCDs used the normal color order, so this fix was the cause (13 to 19 November) | All eyes looked blue for six days |
| Lost context | It flashed the leg program onto the eyes-only S3. It mixed up the eye numbers in the guide with the numbers in the program (19 November) | All eyes went dark, then more eyes stopped working |
| Wrong advice | It told me to leave the reset wire floating (26 November). On 28 November this turned out to be wrong | All eight LCDs went dark or changed color together |
| "Fixed" without checking | It said the control screen was fixed while its buttons were still broken (28 November) | Stand and walk did not work |
| Design without enough checking | It designed the eye dome without checking the abdomen post and the leg motions. It came out when I asked "Did you check that it does not hit the legs?" (26 to 28 November) | Two prints were wasted |
| Actions without asking | A restart without warning, a stop command while I was driving from my phone, publishing the website before my approval, and sending a file with the course default Wi-Fi password to a private repository | The eyes went dark, the leg connection dropped, and the publishing steps were broken |

The AI admitted its mistakes when I pointed them out, and fixed them. But I found most of the mistakes by looking at the real robot. The AI found few of them by itself.

#### 4.2 The broken leg

Following the AI blindly could lead to fatal mistakes, and a leg actually broke once. The servo of the L2 leg (left rear) broke and the leg went limp. It started to act strangely when I first connected wall power and began to move it, and then it broke. I replaced the servo.

The day before, I had widened the range of the hip joints, because the walking motion was cut in half by the joint limits (L2 went from 85 to 135 degrees to 85 to 180 degrees). Before widening, I moved each joint one by one while the robot was sitting, so no weight was on the legs. Honestly, I did not know how far it was safe to widen, or how to do it safely, so I widened it by "just trying". Around the same time I also adjusted the power supply voltage. The break happened close to both the wider range and the first use of wall power. I do not know which one was the cause, or whether it was something else.

#### 4.3 Course materials

- The guide says that fitting the S3 body is "not yet verified", so mounting my widened body was up to me.
- The guide calls its joint directions "planned values not yet verified on hardware", and some joints did not match the real robot.
- The robot could not stand with the default joint range. The materials do not say how far the range can be widened to stand and walk, or what to watch out for, so I widened it by trial and error.
- The materials gave conflicting descriptions of the OE pin.
- When the connection to the servo board drops once, the reference firmware refuses commands until a reboot. In my own copy I added automatic reconnection.
- With large images, the board does not boot with the default settings.
- The materials did not cover the case where the S3 gets stuck waiting for upload, or how to recover from it.

#### 4.4 Workload and time

I did this work in parallel with assignments for other classes. Presentations and assignments piled up, and finding time was very hard. The hardest part was connecting all the displays. Displays would not turn on, or not all eight would work, and finding the causes took many days.

#### 4.5 The limits of hardware

I wanted to do many things, like adding a camera and eight displays. But in the end there was one eye I could not get working. I think the cause was a lack of power, or the S3 not being strong enough. Even with more power supplied, it was not enough and became unstable. If I gave up that one eye, the robot worked as it is.

Looking back, even when giving up one display would have been enough, I was fixated on fixing that one, and in the end I could not fix it. The cause was clearly a lack of power, and the pins may have become weak. One S3 has limits, and since this is a hardware problem, it is hard to overcome no matter how hard you try.

Hardware has limits. You cannot add every part you want, and it does not always move the way you want. Even with an ambitious plan at the start, you cannot know if it will work until you try. With a second board I could have added a camera, but that would be a new update needing several more weeks of work.

---

### 5. Gaps between simulation or design and the real robot

#### 5.1 Size, weight and center of gravity (abdomen)

| | |
|---|---|
| Expected | In CAD, the lattice abdomen at 2.25 times scale (252 × 198 × 162 mm) fit the print bed and could be mounted |
| Observed | When printed, it was too big and heavy, and the robot fell backwards |
| What I tried | I remade it at half size with thinner bars. This solved it |
| Still unknown | I did not measure the real center of gravity, or how much weight the SG90 servos can hold |
| Proposal | In Robot Atlas or the simulation, let students add the weight and position of new parts and check whether the robot can still stand. Give a rough guide to the load the servos can hold |

#### 5.2 Power

| | |
|---|---|
| Expected | The course power setup could run the legs and extra displays at the same time |
| Observed | The S3 reset the moment the robot stood up. Legs plus eight displays plus Wi-Fi was unstable. With a legs-only program, it could stand |
| What I tried | Powering the servos one after another, a slower stand motion, and adjusting the supply voltage. These helped to some degree. At one point it could stand on the battery, but it was unstable and I worried that not all displays would stay on. In the end I used direct wall power instead of the battery, and it ran stably |
| Still unknown | I never measured the current. I could not fully separate power, pins and signals as causes |
| Proposal | Add a power budget (servos, LCDs, Wi-Fi) and steps to find the cause of power resets (test legs only, then eyes only) to the materials |

#### 5.3 Signals and wiring (eight LCDs sharing wires)

| | |
|---|---|
| Expected | The LCD spec allows high speed. With separate select wires, eight LCDs can share one set of data wires |
| Observed | As I added LCDs, the far ones stopped showing. I lowered the speed many times, in the end to 1/40 of the start. The cat eye never became stable |
| What I tried | I found and fixed four causes. S3 pins 12 and 13 could not keep up with fast signals, the reset wire was floating, a trace on the carrier board was broken, and the start-up order of the LCDs was wrong |
| My rule of thumb | I think seven displays is the limit for one S3. Seven is on the edge and may not be stable, so about six is safer. This is based on my robot (wire length, number of shared wires, other parts) |
| Still unknown | Why pins 12 and 13 are weak. It may be only my board, or common to this board type |
| Proposal | List the S3 pins to avoid, and a rule of thumb for adding displays, in the materials. Share the tool that reads back the state of each LCD as a course tool |

#### 5.4 Color (simulation and LCD)

| | |
|---|---|
| Expected | The LCDs would show the same colors as the browser simulation |
| Observed | All eyes looked blue |
| What I tried | The cause was a setting that swapped red and blue. I found it with a color test card and removed the setting |
| Proposal | As the first display check, provide a test that shows solid colors and a color card |

#### 5.5 Joint directions and range

| | |
|---|---|
| Expected | With the guide's joint directions and ranges, the robot could stand and walk |
| Observed | Some joints turned the wrong way. The robot could not stand with the default range, and walking was cut short by the range, so it stepped in place |
| What I tried | I checked each joint by pausing and then moving it a little. I widened the range by 10 degrees at a time. It could walk, but the L2 servo broke once |
| Still unknown | Why the L2 servo broke |
| Proposal | Give guidance on how far the range can be widened and what to watch out for. A way to stop the robot at once (a kill switch) would also help |

#### 5.6 Collisions (eye dome)

| | |
|---|---|
| Expected | A dome designed only from the body size would fit as it is |
| Observed | It cut into the post that holds the abdomen, and hit the upper legs in every motion |
| What I tried | We took the legs from the official Sesame assembly model, replayed all 19 motions of the robot, and redesigned the dome. Two prints had to be redone |
| Still unknown | The turning direction of each joint was estimated and not yet checked on the real robot |
| Proposal | Give students a tool to check whether added parts hit the moving legs, for example motion playback in Robot Atlas |

---

### 6. Looking back on working with AI

Building hardware is in some ways harder than making things with AI alone. I do not think I could have built this from zero with only the AI. But once I got the hang of it, I could repair things myself and understand why they broke.

The AI says "this will work", and I check whether the displays turn on and the legs move. As I repeated this, I could no longer tell whether I was making the robot or the AI was. Sometimes I felt that the AI was putting me to work. But that was also a chimera-like experience, and I enjoyed it while I made the robot.

Looking back, most of the work was a loop. I proposed an idea, the AI showed the way and told me what to do, I checked it on the real robot, the AI fixed the program, and I checked again. For work that stays inside the computer, such as simulations, diagrams, the control screen and diagnostic programs, the AI was fast and useful. Using voice input, I could also work about three times faster than typing. On the other hand, the AI made many mistakes in judgments that depend on the real hardware, such as pin order, reading photos, which program is on which board, and parts hitting each other. These mistakes led to broken parts or wasted material mainly when flashing programs, 3D printing, and changing joint ranges.

If I use AI next year, I want to do the following.

- Have the AI draw wiring diagrams from photos of the real board and its printed labels. Before plugging in, compare the labels and the diagram wire by wire.
- When the AI says "fixed" or "fine", make it say how it checked. If it did not check, make it say so.
- Stop and check myself before any action that could break something, such as flashing, printing or changing joint ranges.
- Keep the pin assignment in one table, and treat only that table as correct, for both the AI and people.
- When stuck, do not keep going around in circles with the AI alone. Ask classmates or teachers early.

---

### 7. How the course could improve

| Area | Proposal |
|---|---|
| Order | Before students add eyes or cameras, show what one S3 board can run (power, pins, number of displays) |
| Wiring plan | When adding more parts (for example from four to eight displays), give time to draw the wiring structure first. Which wires are shared and which are separate. Put example wiring diagrams in the materials. Match the wire color rules to the plan and wire by them |
| Learning in the guide | In the assembly guide, explain what each wire carries (blue, green, red, black), the names of the parts, and the meaning of each wire color, one by one. I learned while building, but I felt I needed to understand this at some point. The hardest part for me was wiring the displays, and that is what I worked on most, so include the wires and colors for adding displays too |
| Ambition and testing | You cannot know whether an ambitious plan will work until you try. Give time to test small things early. Also show how to add a second board (for a camera and so on). Treat deciding early "where to stop" when you hit a limit as a skill to learn |
| Workload | Plan the hardest phases (wiring, integration) with the deadlines of other classes in mind, or split the deadlines |
| Equipment | Make a power supply that shows current, a multimeter and spare servos easy to use |
| Collaboration | Create a shared place to collect the faults students find and how they fixed them |
| Support | Help from peers got me unstuck. Make time and space for students to help each other |
| AI guidance | Always keep in mind that the AI may say something wrong |
| Assessment | Also assess failures and the process of finding their causes |
| Freeze before a show | Teach that stopping changes a few days before a show, to keep the robot stable, is a way to make the show succeed |
| Room for creativity | Keep allowing big changes from the reference robot (a wider body, extra eyes) |

---

### 8. The most valuable changes

1. **Add a guide to the power and pins of one S3, and steps to find the cause of power resets, to the materials.** Many students will likely hit the same wall when they add parts.
2. **Create a way to bring students' findings back into the shared materials.** For example, recovering an S3 stuck waiting for upload, weak pins, a floating reset wire, the color card test, and reading back the state of each LCD.
3. **Give guidance on how far the joint range can be widened and what to watch out for.** I did not know how to widen it safely, widened it by trial and error, and a leg servo broke afterwards.
4. **Cover how to check AI output when working with hardware.**
5. **Make the assembly guide teach the meaning of each wire, each part and each color.** Especially for wiring parts that are added later, such as displays, so students understand what each wire carries.

What should stay the same are the 34-step guide, the safety features of the reference firmware, the digital twin in Robot Atlas, the freedom to modify the robot, the mid-term review, and students working together.

---

### Appendix. Technical evidence

The paths and commits below are in my private project repository.

| Topic | Where |
|---|---|
| How the plan changed | `notes/README.md`, `diary/2026-11-13.md`, `firmware/eyes8/tools/eye_params.py` |
| Widened body | `cad/body/README.md`, `cad/body/make_wide_body.py` |
| Lattice abdomen and its remake | `cad/print/make_organic_abdomen.py`, commits `f6379db`, `b37808d`, `diary/2026-11-13.md` |
| Eye dome and leg collision check | `cad/head/make_eye_dome.py`, `cad/head/check_assembly.py`, `cad/head/legcheck/`, commits `40c2a2e`, `c08d258`, `180d55c` |
| Eye rendering and simulation | `firmware/sesame-s3-eyes/round_eyes.cpp`, `firmware/eyes8/sim/` |
| LCD investigation and diagnostics | `firmware/eyes8/INVESTIGATION_2026-11-28.md`, `firmware/eyes8/probe/eyedoc`, `firmware/eyes8/pin_check.png`, commits `7897d57`, `b4e1266` |
| Signal and wiring fixes | commits `0ac963a`, `276b6eb`, `33f89cf`, `71eff84`, `30f1bbc`, `5bb1e83` |
| Color problem | `firmware/eyes8/ISSUES.md`, commit `67e7d0a`, `diary/2026-11-19.md` |
| Power | `diary/2026-11-10.md`, `diary/2026-11-19.md`, `diary/2026-11-28.md`, commits `07aa37b`, `51cdf62` |
| Joint range and broken leg | `notes/README.md` section 3, `diary/2026-11-28.md` |
| Control screen and logs | commits `47a9ea6`, `6c474e6`, `7d64bea`, `e70997c` |
| Wire colors | `firmware/eyes8/wire_colors.pdf` |
| Changes from the course firmware | `firmware/sesame-s3-eyes/README.md` (from `firmware/sesame-s3` in sim2real, commit `fcb9cc7`) |
| Exhibition state | tag `exhibit-ready-2026-11-28`, commits `5bb1e83`, `ee0b18b` |

---

## 日本語

### 0. 振り返りに用いた資料と、その限界

本稿は、2026年9月24日から12月11日までの制作を対象とする。用いた資料は、制作用リポジトリの Git の履歴(10月29日以降)、絵日記と作業メモ、AI(Claude Code)との作業の記録、そして私自身の記憶である。

9月24日から10月22日までの絵日記は、10月29日に写真から書き起こしたもので、工程の段階には推定が含まれる。11月13日のグリーシャとの設計の話し合い、11月17日の中間講評、12月3日の展示は、作業の記録がほとんど残っていない。グリーシャ側の記録、授業の Slack、教員とのやりとり、aps リポジトリは参照していない。記録がないことは、起きなかったことを意味しない。とくにクラスメイトや教員から受けた助けは記録にほとんど残っておらず、私の記憶にもとづいて書いた。

---

### 1. 要約

本制作では、授業の参照機である四足ロボット Sesame を土台に、8つの動物の目(丸形液晶 GC9A01)をもつ監視ロボット「アダンソン・キマイラ」を制作した。ねらいは、人が機械に「見られている」感覚を過剰に強調し、見る・見られるの関係を体験として提示することにあった。

胴体を拡張し、網目状のお尻と目のドームを 3D プリントで造形した。1つの ESP32-S3 で脚 8 軸と液晶 7〜8 枚を同時に動かし、スマートフォンから歩行やポーズを操作できるようにした。12月3日には FabCafe で展示した。

たくさんの目を付けるという当初の目的は、ある程度達成できた。プログラマーではない私が、このようなロボットを電子工作で一から作れたことに感動した。

一方で、最も大きな学びは、ハードウェアの制作が、AI だけで Web 上で動くコンテンツを作るよりも難しいということだった。AI は図や配線の指示を間違え、以前の内容を忘れることが多かった。AI の指示どおりに作業すると致命的な故障につながる危険があり、実際に脚のサーボが一度壊れ、配線ミスによるショートの危険もあった。最も時間がかかったのは 8 枚のモニターをすべて動かす工程で、何日も要した。行き詰まったときに乗り越えられたのは、グリーシャやクラスメイトの手助けがあったからである。AI とだけでゼロから作れたとは思えない。チームとコミュニティが不可欠だった。

制作は、計画を立て、実物で失敗し、配線の断絶が起こっていないか測って原因をしぼり、設計を縮めるか迂回する、というくり返しで進んだ。構想はカメラ、8つの目、ロボットから見た世界を画面に映し出す仕組みなど野心的なものから始まったが、電力・ピン・信号の限界にぶつかるたびに範囲を絞り、最終的には「目 7 枚、脚、スマホ操作」に落ち着いた。

次の学生のために最も効くと考える変更は、次の 5 つである。

1. S3 1 枚で動かせるものの目安(電力とピン)を、早い段階で示す。
2. 学生が見つけた故障と解決策を、共有の資料に集める仕組みを作る。
3. 可動域をどこまで広げてよいか、何に気をつければよいかの目安を示す。
4. ハードウェアで AI を使うときの確かめ方を、授業の中で扱う。
5. 組み立てガイドで、線と部品と配線の色の意味を一つひとつ学べるようにする。

---

### 2. プロジェクトと意図

#### 2.1 何を作りたかったか

私の関心は監視ロボットにある。いくつもの目やカメラに見られるときの不快さ、クリーピーさを過剰に強調したかった。ただし、単に監視されることではなく、ロボットと眼差しを交わすときに呼び起こされる感情に関心がある。

構想は、制作の中で次のように変わった。

| 時期 | 構想 |
|---|---|
| 10月29日 | 目を 8 つ付ける。メガネ型の DualEye と丸形液晶 6 枚を使い、2 枚ずつ同じ動きをさせる。後でカメラ、スピーカー、会話を足す |
| 11月13日 | グリーシャとの話し合いで、8 つの目をすべて独立にまばたきさせることにした |
| 11月13〜14日 | それぞれの目を異なる動物の目にする。これがキマイラという主題になった |
| 11月28日〜12月3日 | 目 7 枚とスマホ操作で展示した。猫の目は休ませた |

#### 2.2 独自のアプローチ

- Sesame の胴体を、サーボの取り付け寸法を変えずに、左右 30 mm、前後 8 mm 広げた。
- 有機的な網目のお尻と目のドームを、3D プリントで造形した。
- 動物ごとのまばたき(瞬膜、カエルの網目の膜、カメレオンの鱗の輪など)を調べて再現した。
- 絵日記と作業メモを残し、非公開のリポジトリでグリーシャと共有した。

#### 2.3 到達点

- 10月29日に脚 8 軸の向きを確かめて保存し、11月27〜28日には立つ、座る、歩く、ポーズができるようになった。
- 11月28日の夜、丸形液晶 8 枚に初めてすべての目が映った。展示では安定を優先して 7 枚にした。
- スマホと iPad から操作できる画面を作った。目の状態の表示と、自動の起こし直しも含む。
- 12月3日に FabCafe で展示し、作品サイトを公開した。

#### 2.4 展示での気づき

QR コードからサイトを見る人は少なかった。一方で、たくさんの目をもつロボットを動画で撮る人は多く、準備中に話しかけてきた女性は、撮った動画を SNS に上げていた。スマホのリモコンを渡すと、踊らせたりポーズを決めたりして、楽しそうにロボットと関わっていた。「ちょっと怖いから、キルスイッチをちゃんと作った方がいいよ」と言う人もいた。鮮やかな丸いモニターの、気持ち悪くクリーピーな見た目に興味をもって話しかけてくる人が多く、電子工作そのものに関心をもつ人もいた。また、お尻の形状に関心を持つ人もいて、どのようにこのお尻を作ったのかなど、細かいディテールについても尋ねられた。この点に関しては、私が 3D CG のデザイナーであることなども関係していて、CG についてある程度の知識があったので、「こういうお尻の形状を作りたい」など細かい指示を AI に与えてデザインを調整することができた。ある程度3DCGの経験があると、「このような形状はどういう仕組みで作ることができる」などを知っている。そのためデザインの指示を与えるときに具体的なリファレンスや指示も詳細に出しやすく、完成した時の形状を想像することも容易である。そしてモデリングから3Dプリントに関してはほとんどの工程をAIがやることができるということは、3DCGをやってきた人からすると驚愕だった。

次に展示するなら、操作用のスマートフォンを会場に置いておき、誰でも目の前のスマホを触れば動かせるようにしたい。QR コードを読んで自分の携帯からつなぐのは手間で、試す人は少なかった。

---

### 3. うまくいったこと

**組み立てガイドと授業の参照ファームウェア。** 34 ステップのガイドは 10月29日に終えた。ファームウェアの安全装置(heartbeat、可動域の制限、関節ごとの確認済みの印)は最後まで外さずに使い、拡張の土台として機能した。

**仲間との協働。** 行き詰まったとき、グリーシャやクラスメイト(5 人の少人数クラス)の手助けで乗り越えた。グリーシャは、液晶の購入、半分の大きさのお尻の作り直し、8 つの目を独立に動かす設計判断、発表用のイラスト、Robot Atlas 上のデジタルツインを担った。

**1 つずつ確かめる診断。** 8 枚の液晶が映らない問題では、条件を 1 つずつ変えて測った。原因は、弱いピン、浮いていたリセットの線、キャリア基板の線の断線、送る速さの 4 つだった。液晶の状態を読み返す仕組みや、線ごとの診断、ピンの信号の測定、S3 の中に残す記録が役立った。要領をつかんでからは、私自身が怪しいピンを見当づけ、修理できるようになった。

**早い段階での複数モニターのテスト。** 制作の初期から、複数のモニターを動かすテストを何度も行ったのは良かった。ただし、4 枚と 8 枚では、動かすための構造がまったく違った。4 枚の OLED は線の少ない方式(I2C)で動いたが、8 枚の丸形液晶では、データの線を全員で分け合い、どの液晶に送るかを別の線で 1 枚ずつ選ぶ構造(SPI と CS)が必要だった。枚数を増やすときは、シンプルな動かし方をよく考える必要がある。その設計図さえできてしまえば、配線そのものはそれほど難しくない。

また、配線では、どの線がどの色かがとても大切だった。整理整頓のために、線の色はなるべく設計図どおりにそろえたほうがよい。今回は役割ごとに色を固定し、色の早見表を作った。

**AI が確かに助けた領域。** 診断用のプログラム、目のシミュレーション、配線の色分け図、操作画面、絵日記と作業メモの整理では、AI は速く有効だった。目のドームが脚とぶつからないかも、ロボットの全 19 種の動作を再生して確かめた。

**講評と、展示に向けた判断。** 11月17日の中間講評は、とてもシンプルな形での発表になってしまった。しかし、目指す最終的な形には着実に近づいていた。講評で受けた「失敗を見せる」という助言にしたがい、発表と記録で失敗を隠さない方針にした。本番までは、その形を壊さずに、いちばん良い状態で展示できることを優先した。下手に手を加えると、壊れたり、モニターの調子が悪くなったりする危険があったため、最後はそれ以上何も触らず、なるべく安定した状態で展示した。

---

### 4. うまくいかなかったこと

#### 4.1 AI の誤りと、その影響

AI は図を書き間違え、配線の指示をミスし、前に言ったことを忘れた。そのたびに「できない」と詰まることがあった。主な誤りは次のとおりである。

| 種類 | 何が起きたか | 影響 |
|---|---|---|
| 図の誤り | S3 のピンの図が左右反転していた(11月10日、13日)。私が実物と比べて気づいた | 信号線が別の列に挿され、液晶が映らなかった |
| 写真の読み違い | 反射を「赤く光っている」と言い、何も挿さっていない 5V に「赤い線がある」と言った(11月13日) | 不要な抜き差しをした |
| 逆効果の修正 | 液晶が青く映る問題に、赤と青を入れ替える設定を入れた。実際には液晶はふつうの色の順番で、その修正自体が原因だった(11月13〜19日) | 6 日間、すべての目が青かった |
| 文脈の喪失 | 目専用の S3 に脚用のプログラムを書き込んだ。説明書の目の番号と、プログラムの番号を取り違えた(11月19日) | すべての目が消えた。映らない目が増えた |
| 誤った助言 | リセットの線を浮かせるよう助言した(11月26日)。11月28日に誤りと分かった | 8 枚がまとめて消えたり、色が変わったりした |
| 確かめない「直った」 | 操作画面のボタンを壊したまま「直した」と報告した(11月28日) | 立つ、歩くが動かなかった |
| 確かめの足りない設計 | 目のドームを、お尻の柱と脚の動きを確かめずに設計した。私が「脚と干渉しないかチェックした?」と尋ねて発覚した(11月26〜28日) | 2 回分の印刷が無駄になった |
| 確認なしの操作 | 予告なしの再起動、スマホで操作中の停止命令、確認前のサイト公開、授業の初期 Wi-Fi パスワードを含むファイルの送信(非公開のリポジトリ) | 目が消えた。脚の通信が切れた。公開の手順が崩れた |

AI は誤りを指摘されると認めて直した。しかし、多くの誤りは私が実物を見て気づいたもので、AI が自分で見つけたものは少なかった。

#### 4.2 脚の故障

AI の言いなりになって作ると致命的なミスで壊れる可能性があり、実際に脚が一度壊れた。L2(左後ろ)の脚のサーボが壊れ、脚が骨抜きになった。初めてコンセントの電源をつないで動かし始めたときに調子が悪くなり、そのまま壊れたため、サーボそのものを交換した。

故障の前日には、歩行が可動域で半分ほど削られていたため、付け根の関節の範囲を広げていた(L2 は 85〜135° から 85〜180° へ)。広げる前の確認は、座った状態、つまり脚に体重がかからない状態で 1 本ずつ動かして行った。正直なところ、どこまで広げてよいのか、どうすれば安全なのかは分からず、「なるべくやってみる」という形で広げてしまった。また、同じころに電源の電圧も調整している。故障の時期は「可動域の拡大」と「コンセントの電源の使用開始」の 2 つと近いが、どちらが原因か、あるいは別の原因かは分からない。

#### 4.3 授業の資料に関すること

- ガイドには「S3 ボディへの適合は未確認」とあり、拡張した胴体の取り付けは学生の判断に委ねられた。
- ガイドの関節の向きは「実機で未確認の予定値」とされ、実機と一致しない関節があった。
- 初期の可動域では立てなかった。立つ、歩くために範囲をどこまで広げてよいか、何に気をつければよいかが資料になく、手探りで広げるしかなかった。
- OE ピンについて、資料の中の説明が食い違っていた。
- 参照ファームウェアは、脚の制御基板との通信が一度切れると、再起動まで操作を受けつけない。私の制作用のコピーでは、自動でつなぎ直すようにした。
- 大きな画像を載せると、既定の設定では起動しない。
- S3 が書き込み待ちのまま止まる現象と、その復旧の手順が、資料になかった。

#### 4.4 作業量と時間

本制作は、ほかの授業の課題と並行して進めた。プレゼンテーションや課題が重なり、時間の確保が非常に大変だった。最も大きな苦労は、モニターをすべて接続する工程だった。モニターがうまくつかない、8 枚すべてが動作しない、という状態が続き、原因の特定に何日もかかった。

#### 4.5 ハードウェアの限界

やりたいことは多くあった。カメラを付けたい、8 個のモニターを付けたい、などである。しかし最終的に、目を 1 つだけ付けられなかった。原因は電力不足、あるいは S3 のパワー不足であり、電力を供給しても足りずに不安定になったと考える。その 1 つをあきらめれば、今の状態で動いた。

振り返ると、1 枚をあきらめれば済む状況であっても、私はその 1 枚を直すことに執着し、最終的には直しきれなかった。原因は明らかにパワー不足であり、ピンの力が弱まっている可能性もある。1 つの S3 でできることには限界があり、それはどれだけ工夫してもハードウェアの問題なので難しい。

ハードウェアには限界があり、付けたい部品を何でも付けられるわけでも、思った通りに動くわけでもない。最初に野心的な構想を立てても、それが実際にできるかどうかは、やってみないと分からない。基板をもう 1 枚組めばカメラなども付けられたが、それは新たにもう数週間の作業が必要な新しいアップデートとなる。

---

### 5. シミュレーション・設計と実物のずれ

#### 5.1 寸法・重量・重心(お尻)

- **期待:** CAD 上では、2.25 倍の網目のお尻(252 × 198 × 162 mm)が印刷台に収まり、取り付けられるはずだった。
- **実際:** 刷り上がると大きく重すぎ、ロボットが後ろへ倒れた。
- **試したこと:** 半分の大きさで、棒も細くして作り直した。これで解決した。
- **分からないこと:** 実際の重心の位置と、サーボ(SG90)が支えられる重さの上限は測っていない。
- **提案:** Robot Atlas やシミュレーションで、追加する部品の重さと重心を入れて「立てるか」を事前に見られるようにする。サーボが支えられる重さの目安を示す。

#### 5.2 電力

- **期待:** 授業の電源の構成で、脚と追加のモニターを同時に動かせるはずだった。
- **実際:** 立つ瞬間に S3 がリセットした。脚とモニター 8 枚と Wi-Fi を合わせると不安定になった。脚だけのプログラムでは立てた。
- **試したこと:** サーボに力を入れる順番をずらす、ゆっくり立つ動きにする、電源の電圧を調整する、などを試し、一定の効果はあった。バッテリーで立てた時期もあったが、動作が不安定になり、モニター全部が安定しないおそれがあったため、最終的にはバッテリーではなく直接の電源(コンセント)にした。これで安定して動いた。
- **分からないこと:** 電流を実測していない。電力、ピン、信号のどれが主な原因かは切り分けきれていない。
- **提案:** 電力の目安表(サーボ、液晶、Wi-Fi の消費)と、電気不足によるリセットの原因を切り分ける手順(脚だけ、目だけで試す)を資料に入れる。

#### 5.3 信号と配線(8 枚の液晶で線を共有)

- **期待:** 液晶の仕様では高速で送れる。選ぶ線を分ければ、8 枚を同じデータの線で動かせるはずだった。
- **実際:** 枚数を増やすと、遠い液晶から映らなくなった。送る速さを何度も下げ、最後は当初の 40 分の 1 にした。猫の目は最後まで安定しなかった。
- **試したこと:** 4 つの原因を見つけて直した。S3 の一部のピン(12 番、13 番)が速い信号に追いつかないこと、リセットの線が浮いていたこと、キャリア基板の線が切れていたこと、液晶を起こす前の手順である。
- **経験からの目安:** S3 1 つでモニターを付けるなら 7 個が限界だと考える。7 個だとぎりぎりで安定しないおそれがあるので、6 個くらいにしておくほうがよい。ただし、これは私のロボット(配線の長さ、共有する線の数、ほかの部品)での経験にもとづく目安である。
- **分からないこと:** 12 番、13 番のピンが弱い理由(この基板だけの個体差か、同じ型の基板に共通か)は分からない。
- **提案:** S3 で避けたほうがよいピンと、モニターを増やすときの目安を資料に入れる。液晶の状態を読み返す診断を、授業の道具として共有する。

#### 5.4 色(シミュレーションと液晶)

- **期待:** ブラウザのシミュレーションと同じ色で、液晶に映るはずだった。
- **実際:** すべての目が青く映った。
- **試したこと:** 原因は赤と青を入れ替える設定だった。色見本を映すテストで切り分け、設定を取り消して直した。
- **提案:** 表示の最初の確認として、単色と色見本を映すテストを用意する。

#### 5.5 関節の向きと可動域

- **期待:** ガイドの値どおりに関節の向きと範囲を設定すれば、立って歩けるはずだった。
- **実際:** 向きが逆の関節があった。初期の範囲では立てず、歩くときも範囲で動きが削られ、その場で足踏みになった。
- **試したこと:** 1 関節ずつ、止めてから少しだけ動かして向きを確かめた。範囲は 10° ずつ広げた。歩けるようになったが、L2 のサーボが一度壊れた。
- **分からないこと:** L2 のサーボが壊れた原因。
- **提案:** 可動域をどこまで広げてよいか、何に気をつければよいかの目安を資料に示す。すぐに止める方法(キルスイッチ)もあるとよい。

#### 5.6 形の干渉(目のドーム)

- **期待:** 胴体の寸法だけで設計したドームが、そのまま付くはずだった。
- **実際:** お尻を支える柱に食いこみ、脚の付け根とはすべての動作でぶつかる設計だった。
- **試したこと:** Sesame の公式の組立図から脚を取り出し、ロボットの全 19 種の動作を再生して確かめ、設計し直した。印刷は 2 回やり直しになった。
- **分からないこと:** 関節の回る向きは推定で、実機ではまだ確かめていない。
- **提案:** 追加の部品が脚の動きとぶつからないかを確かめる道具(Robot Atlas の動作の再生など)を、学生が使える形にする。

---

### 6. AI との協働をふり返る

ハードウェアは、AI だけで何かを作るよりも難しいところがある。AI とだけでゼロから作れたとは思えない。一方で、要領をつかんでからは、自分で修理し、何が原因で壊れたかが分かるようになった。

AI が「これでできる」と言い、私がモニターがつくか、脚が動くかを確かめる。この作業をくり返すうちに、私が作っているのか AI が作っているのか分からなくなった。私自身が AI に働かされているような感覚もあった。しかし、それもキマイラ的な経験であり、面白いと思いながら作った。

振り返ると、作業の多くは「私が提案し、AIが道筋を示して私に指示をし、私が実物で確かめる、AI がプログラムを直し、また私が確認する」の循環だった。シミュレーション、図、操作画面、診断のプログラムなど、コンピューターの中で完結する作業では、AI は速く有効だった。また、音声認識を使うことで、タイピングするよりも3倍ぐらい早く物事を進めることができた。反対に、ピンの並び、写真の見方、どの基板に何が書き込まれているか、部品どうしの干渉など、実物の状態に左右される判断で誤りが多かった。そうした誤りが実物の故障や材料の無駄につながったのは、主にプログラムの書き込み、3D プリント、可動域の変更のときだった。

来年 AI を使うなら、次のようにしたい。

- 配線の図は、実物の写真と基板の印字をもとに描かせる。挿す前に、印字と図を 1 本ずつ照らし合わせる。
- 「直った」「大丈夫」には、何で確かめたかを必ず添えさせる。確かめていないものは、確かめていないと書かせる。
- 書き込み、印刷、可動域の変更など、物を壊しうる操作の前には、自分で止まって確認する。
- ピンの割り当ては 1 枚の表にまとめ、AI にも人にも、それだけを正とする。
- 行き詰まったら AI とだけで回り続けず、早めに仲間や教員に相談する。

---

### 7. 授業への提案

| 観点 | 提案 |
|---|---|
| 順序 | 目やカメラなどを足す前に、「S3 1 枚でできることの目安」(電力、ピン、モニターの枚数)を示す |
| 設計図 | 部品の数を増やすとき(例:モニター 4 枚から 8 枚)は、作る前に配線の構造(どの線を共有し、どの線を分けるか)を設計図にする時間を設ける。参考になる配線図の例を資料に置く。線の色の決まりを設計図とそろえ、そのとおりに配線する |
| ガイドで学べるように | 組み立てガイドの中で、線の意味(青・緑・赤・黒の線がそれぞれ何を運ぶか)、部品の名前、配線の色の意味を、一つひとつ理解できるようにする。私は作りながら勉強したが、ある段階で理解しておく必要があると感じた。最も大変だったのはモニターの配線で、そこに最も向き合ったので、モニターを付けるときの線と色の意味も含める |
| 野心と検証 | 野心的な構想は、やってみないと実現できるか分からない。早い段階で小さく試す時間を設ける。2 枚目の基板を足す方法(カメラなど)も示す。限界に当たったとき「どこで止めるか」を早めに判断することも、学ぶべき技能として扱う |
| 作業量 | ほかの授業の課題や発表が重なる時期を見越して、配線や統合の山場の時期を調整する。または締め切りを分ける |
| 機材 | 電流が見える電源、テスター、予備のサーボを使いやすくする |
| 協働 | 学生が見つけた故障と直し方を集める、共有の場を作る |
| 支援 | 仲間の助けが行き詰まりを解いた。学生どうしで助け合える時間と場を作る |
| AI の指導 | AIが間違ったことを言う可能性は、常に考えておいた方がいい |
| 評価 | 失敗と、その原因を調べた過程も評価する。 |
| 展示前の凍結 | 展示の数日前からは変更を止め、安定した状態を守るという判断を、展示を成功させるための方法として教える |
| 創造の余地 | 参照機から大きく外れる改造(体の拡張、目の追加)を許した点は、そのまま残す |

---

### 8. 最も価値のある変更

1. **S3 1 枚の電力とピンの目安、そして電気不足によるリセットの原因を切り分ける手順を、資料に入れる。** 多くの学生が、部品を足すときに同じ壁に当たると考えられる。
2. **学生の発見を共有の資料に戻す仕組みを作る。** たとえば、書き込み待ちで止まった S3 の復旧、弱いピン、浮いたリセットの線、色見本のテスト、液晶の状態の読み返しである。
3. **可動域をどこまで広げてよいか、何に気をつければよいかの目安を示す。** 私は安全な広げ方が分からず、手探りで広げてしまい、その後に脚のサーボが壊れた。
4. **ハードウェアで AI を使うときの確かめ方を扱う。**
5. **組み立てガイドで、線と部品と色の意味を学べるようにする。** とくに、モニターのように後から足す部品の配線について、どの線が何を運ぶのかを理解できるようにする。

変えずに残すべきものは、34 ステップのガイド、参照ファームウェアの安全装置、Robot Atlas のデジタルツイン、改造の自由、中間講評、そして学生どうしの協働である。

---

### 付録:技術的な根拠

| 内容 | 場所 |
|---|---|
| 構想の変化 | `notes/README.md`、`diary/2026-11-13.md`、`firmware/eyes8/tools/eye_params.py` |
| 胴体の拡張 | `cad/body/README.md`、`cad/body/make_wide_body.py` |
| お尻(網目)と作り直し | `cad/print/make_organic_abdomen.py`、コミット `f6379db`、`b37808d`、`diary/2026-11-13.md` |
| 目のドームと脚の干渉の検証 | `cad/head/make_eye_dome.py`、`cad/head/check_assembly.py`、`cad/head/legcheck/`、コミット `40c2a2e`、`c08d258`、`180d55c` |
| 目の描画とシミュレーション | `firmware/sesame-s3-eyes/round_eyes.cpp`、`firmware/eyes8/sim/` |
| 液晶の調査と診断 | `firmware/eyes8/INVESTIGATION_2026-11-28.md`、`firmware/eyes8/probe/eyedoc`、`firmware/eyes8/pin_check.png`、コミット `7897d57`、`b4e1266` |
| 信号と配線の修正 | コミット `0ac963a`、`276b6eb`、`33f89cf`、`71eff84`、`30f1bbc`、`5bb1e83` |
| 色の問題 | `firmware/eyes8/ISSUES.md`、コミット `67e7d0a`、`diary/2026-11-19.md` |
| 電力 | `diary/2026-11-10.md`、`diary/2026-11-19.md`、`diary/2026-11-28.md`、コミット `07aa37b`、`51cdf62` |
| 可動域と脚の故障 | `notes/README.md` 3 章、`diary/2026-11-28.md` |
| 操作画面と記録 | コミット `47a9ea6`、`6c474e6`、`7d64bea`、`e70997c` |
| 配線の色 | `firmware/eyes8/wire_colors.pdf` |
| 授業ファームからの変更点 | `firmware/sesame-s3-eyes/README.md`(元は sim2real の `firmware/sesame-s3`、コミット `fcb9cc7`) |
| 展示用の状態 | タグ `exhibit-ready-2026-11-28`、コミット `5bb1e83`、`ee0b18b` |
