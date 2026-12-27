# 抖音「假如」架空推演短视频 BGM 调研笔记

调研时间: 2026-12-21 (Asia/Shanghai)
调研范围: 抖音站内检索为主, 辅以 Shazam, 酷狗, Last.fm, Apple Music, 哔哩哔哩公开页面。
标注规则: [工具事实] 表示来自检索工具或网页直接返回的内容, 后附出处链接; [推断] 表示基于事实的分析解释, 不作为既定结论。
本地资产: agent-video-driver/templates/whatif/bgm/electrosouls.mp3 (只读核对, 未修改)。

## 一、曲目事实卡

- 曲名: ELECTROSOULS (各平台与抖音文案拼写一致, 个别视频写作 ELECTROSOULS 连写)。[工具事实]
  出处: https://www.shazam.com/song/1893440562/electrosouls
  出处: http://www2.kugou.kugou.com/yueku/v9/album/single/183639882-91.html

- 作者/署名: 表演者 Hardx, NX!ZE (Shazam 拼写 NXZE); 乐手 HRXSTAL; 制作人 Emir Tuter, Egor Somov; 作曲 Sidorkin Vladislav。[工具事实]
  出处: https://www.shazam.com/song/1893440562/electrosouls
  备注: 抖音视频 7718457815560129683 文案写为「作曲: -HARDX/NX,ZE/HRXSTAL-」, 与上述署名体系一致, 仅断句不同。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7718457815560129683

- 版本体系: EP《ELECTROSOULS (Versions)》共 6 版, 分别为 ELECTROSOULS, ELECTROSOULS (Slowed), ELECTROSOULS (Ultra Slowed), ELECTROSOULS (Sped Up), ELECTROSOULS (Best Part), ELECTROSOULS (Best Part Slowed); 平台归类为纯音乐。[工具事实]
  出处: http://www2.kugou.kugou.com/yueku/v9/album/single/183639882-91.html
  出处: https://www.shazam.com/song/1893440562/electrosouls
  备注: 架空推演视频实际使用的多为 Slowed/降调版, 文案另有标注「纯器乐版」「纯音乐」的写法。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7721226679527679419
  出处: https://www.iesdouyin.com/share/video/7718984668250457704

- 发行时间: 2026-04-17, 厂牌 broke, 收录于 EP《ELECTROSOULS (Versions) - EP》。[工具事实]
  出处: https://www.shazam.com/song/1893440562/electrosouls
  出处: https://www.last.fm/zh/music/HardX
  出处: http://www2.kugou.kugou.com/yueku/v9/album/single/183639882-91.html

- 时长: 可获取的平台摘要中未列出各版本单曲时长。[工具事实]
  本地资产 agent-video-driver/templates/whatif/bgm/electrosouls.mp3: 时长 240.039 秒, 码率 128 kbps, 容器 mp3, ID3v2.4; 标签内 comment 字段含一条抖音 vid; 标签未写明曲目版本。[工具事实] (本地 ffprobe 读取, 未修改文件)
  检索到的视频切片时长: 7718457815560129683 为 155.634 秒, 7718984668250457704 为 164.444 秒, 7721226679527679419 为 140.179 秒。[工具事实]
  本地资产对应 EP 哪一版本, 仅凭元数据无法确认。[推断]

- 速度与风格: Shazam 标注原版 BPM 127, 流派 Electronic; 抖音视频标签另使用 hardtekk, hardstyle, phonk, funk, 电子音乐推荐等说法。[工具事实]
  出处: https://www.shazam.com/song/1893440562/electrosouls
  早期包络节拍分析草稿 (scripts/tempo_fit.py, 结果见 analysis/env.npz) 估出节拍约 108.34 BPM, 四分周期约 0.554 秒; 正式拟合结果为 108.32 BPM, 四分周期 0.55391 秒; 早期估值仅作草稿记录, 与降调/降速处理后的听感方向一致, 不作版本判定依据。[工具事实]
  Shazam 记录过去 7 天用户最常识别的片段位于 00:35 附近。[工具事实]
  出处: https://www.shazam.com/song/1893440562/electrosouls

## 二、样本表

说明: 点赞数与评论数为检索时点快照, 不同次检索可能有小幅浮动; 「明确绑定」指文案, 标题或片尾署名中出现曲名 ELECTROSOULS, 或出现「假如の小曲」并指明该曲。

### 2.1 明确标注 ELECTROSOULS 的视频

| 标题 | 完整链接 | 发布时间 | 点赞 | 评论 | 文案或 ASR 摘要 | 是否明确提到该曲或「假如の小曲」 |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [冷门hardtekk]ELECTROSOULS (Slowed)——Hardx/NX!ZE | https://www.iesdouyin.com/share/video/7704998245797904037 | 2026-11-06 18:08 | 34124 | 859 | 文案「ELECTROSOULS (Slow)」; 音乐向推荐, 未提假如 | 明确提到曲名, 未用「假如の小曲」 |
| Hardtekk, 墨水游戏の小曲, ELECTROSOULS | https://www.iesdouyin.com/share/video/7705067963715764842 | 2026-11-06 22:38 | 2909 | 73 | 标题挂「墨水游戏の小曲」别称; ASR 片段「你需要我的心」 | 明确提到曲名; 别称是墨水游戏の小曲 |
| [冷门音乐]ELECTROSOULS (Slowed)——Hardx/NX!ZE | https://www.iesdouyin.com/share/video/7707665308962635882 | 2026-11-13 22:37 | 2116 | 141 | 音乐向推荐; ASR 片段「meet me by harry's friends」 | 明确提到曲名 |
| ELECTROSOULS!领域展开! | https://www.iesdouyin.com/share/video/7707824975750663466 | 2026-11-14 08:57 | 90993 | 1913 | 音乐向爆款; ASR 片段「啊啊啊!」 | 明确提到曲名 |
| 墨水游戏の小曲 Hardstyle, 歌名 ELECTROSOULS - HARDX&NX!ZE&HRXSTAL | https://www.iesdouyin.com/share/video/7710230346093098048 | 2026-11-20 20:31 | 17656 | 1027 | 标题写明三位署名; ASR 片段「give me my heart, ah ah ah」 | 明确提到曲名; 别称墨水游戏の小曲 |
| 「帷幕拉开, 准备迎接对峙」《ELECTROSOULS》降调 | https://www.iesdouyin.com/share/video/7715740628759636401 | 2026-12-05 16:54 | 18301 | 1622 | 文案「什么图能卡上这首音乐? 帷幕拉开, 准备迎接对峙。《ELECTROSOULS》降调」 | 明确提到曲名, 标注降调 |
| 「如果轴心国赢了…」《ELECTROSOULS》 | https://www.iesdouyin.com/share/video/7717971844518886555 | 2026-12-11 17:12 | 10155 | 300 | 架空推演标题; 文案拆解低鼓律动, 落差奖励, 约 130 BPM, 纯器乐为主等听感特征 | 明确提到曲名 |
| 《ELECTROSOULS (Slowed)》合集: 古巴导弹危机, 丧尸病毒在纽约爆发 | https://www.iesdouyin.com/share/video/7718349788757155749 | 2026-12-12 17:39 | 33 | 7 | 文案「古巴导弹危机: 万一。假如古巴危机没有人退让」「假如丧尸病毒在纽约爆发」等多条架空情景合集 | 明确提到曲名与版本 |
| 「假如这一切都没发生」#ELECTROSOULS (Slowed) | https://www.iesdouyin.com/share/video/7718457815560129683 | 2026-12-13 00:38 | 27458 | 1117 | ASR 与文案一致: 0.9 降调完整版; 作曲 HARDX/NX,ZE/HRXSTAL; 「前奏中请欣赏 ELECTROSOULS (Slowed)」; 视频时长 155.634 秒 | 明确绑定「假如」slogan 与曲名 |
| 假如这一切都没发生… #ELECTROSOULS #FUNK #硬曲 | https://www.iesdouyin.com/share/video/7718721629069131442 | 2026-12-13 17:42 | 325 | 102 | 文案「《ELECTROSOULS》纯音乐请欣赏」 | 明确绑定「假如」slogan 与曲名 |
| 假如の小曲 #纯音乐 #高燃音乐推荐 #电子音乐推荐 | https://www.iesdouyin.com/share/video/7718984668250457704 | 2026-12-14 10:42 | 67 | 2 | ASR「《ELECTROSOULS》(SLOWED)纯音乐请欣赏。」; 视频时长 164.444 秒 | 明确使用别称「假如の小曲」并指明该曲 |
| 1812 拿破仑架空推演, BGM: 《ELECTROSOULS (Slowed)》 | https://www.iesdouyin.com/share/video/7719100456793918756 | 2026-12-14 18:12 | 173 | 5 | 文案为拿破仑渡过涅曼河后的平行推演; 标题明确写 BGM《ELECTROSOULS (Slowed)》; 标签含 #架空推演 #如果历史 | 明确标注配乐曲名 |
| 假如美国联邦政府突然消失: 第一天, BGM: Hardx&NX!ZE - ELECTROSOULS | https://www.iesdouyin.com/share/video/7720843198582623531 | 2026-12-19 10:54 | 326 | 7 | 文案为白宫, 五角大楼消失后的国际反应推演; 标题标注 BGM Hardx&NX!ZE - ELECTROSOULS; 标签 #假如历史 #沙盘推演 #架空 | 明确标注配乐曲名与作者 |
| 假如 2026 年的中国出现在二战前夜, 原版无损 ELECTROSOULS 逐帧卡点 | https://www.iesdouyin.com/share/video/7720886245986962707 | 2026-12-19 13:41 | 534 | 11 | 文案写明「3D 地形浮雕 + 60 帧原生动画 + 原版无损 ELECTROSOULS 逐帧卡点」; 标签含 #ELECTROSOULS | 明确提到曲名与卡点用法 |
| 「假如这一切都没有发生」#ELECTROSOULS #超燃BGM | https://www.iesdouyin.com/share/video/7720974512984295158 | 2026-12-19 19:24 | 98 | 9 | 标题直接挂 slogan 与 ELECTROSOULS 标签 | 明确绑定「假如」slogan 与曲名 |
| 假如美国联邦政府突然消失: 第 6 天-上, BGM: Hardx&NX!ZE - ELECTROSOULS | https://www.iesdouyin.com/share/video/7721212366020496678 | 2026-12-20 10:47 | 45 | 1 | 同系列续集; 标题标注 BGM Hardx&NX!ZE - ELECTROSOULS | 明确标注配乐曲名与作者 |
| [架空历史]1940 年, 假如苏联真的加入, 配乐: Hardx / NX!ZE《ELECTROSOULS》(纯器乐版) | https://www.iesdouyin.com/share/video/7721226679527679419 | 2026-12-20 11:43 | 2246 | 108 | ASR 全文为架空推演字幕与时间轴; 片尾署名「配乐: Hardx / NX!ZE《ELECTROSOULS》(纯器乐版)」; 作者 D4C_47; 视频时长 140.179 秒; 本片无旁白, 纯字幕 + 音乐卡点 + 程序化地图演绎 | 明确标注配乐曲名, 版本与作者 |

### 2.2 对照样本: 架空推演但未具名配乐

以下视频属于「假如」架空推演题材, 但文案仅写「背景音乐版权归原作者所有」或未写配乐, 无法据检索结果判定是否使用 ELECTROSOULS, 单列对照, 不计入绑定证据。

| 标题 | 完整链接 | 发布时间 | 点赞 | 评论 | 文案摘要 | 配乐标注情况 |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 假如第三次世界大战爆发, 人类能撑多久? | https://www.iesdouyin.com/share/video/7713845683869994267 | 2026-11-30 14:21 | 23333 | 438 | 基于普林斯顿 Plan A 模拟等公开研究的核战推演; 结尾写「背景音乐版权归原作者所有」 | 未具名 |
| 假如苏联没有解体? 沙盘推演平行世界 | https://www.iesdouyin.com/share/video/7714310358894136630 | 2026-12-01 20:24 | 53911 | 128 | 1991 年后的架空时间线; 结尾写「背景音乐版权归原作者所有」 | 未具名 |
| 假如欧盟成为一个国家 | https://www.iesdouyin.com/share/video/7716038530472444736 | 2026-12-06 12:10 | 169 | 14 | 欧盟扩为欧罗巴联邦的推演; 未写配乐 | 未具名 |
| 假如现在的中国穿越回二战时代 | https://www.iesdouyin.com/share/video/7720409177226579227 | 2026-12-18 06:50 | 31381 | 644 | 现代中国整体回到 1942 年的架空短片; 未写配乐 | 未具名 |
| 假如欧洲一夜抹去国界合为一国 | https://www.iesdouyin.com/share/video/7720650864754543935 | 2026-12-18 22:28 | 562 | 8 | 38 国合并的地缘推演; 未写配乐 | 未具名 |
| 假如整个欧洲一夜之间统一成一个国家 | https://www.iesdouyin.com/share/video/7720672207818493210 | 2026-12-18 23:51 | 5149 | 50 | 欧洲联邦航线与入邦协议推演; 未写配乐 | 未具名 |
| 假如中国回到 1840 年 | https://www.iesdouyin.com/share/video/7721204434429162411 | 2026-12-20 10:17 | 926 | 119 | 现代中国替换清朝的推演; 未写配乐 | 未具名 |

## 三、绑定证据与时间线

### 3.1 明确绑定的证据

- 视频 7718457815560129683: 标题与文案同时出现「假如这一切都没发生」与「ELECTROSOULS (Slowed)」, 并给出 0.9 降调完整版与作曲署名; ASR 复核与文案一致。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7718457815560129683
- 视频 7718984668250457704: 标题直接使用「假如の小曲」, 文案指明《ELECTROSOULS》(SLOWED); 这是检索范围内把「假如の小曲」这一叫法与该曲直接对应起来的样本。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7718984668250457704
- 视频 7719100456793918756: 拿破仑 1812 架空推演, 标题明确写 BGM《ELECTROSOULS (Slowed)》。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7719100456793918756
- 视频 7720843198582623531 与续集 7721212366020496678: 美国联邦政府消失系列, 标题标注 BGM Hardx&NX!ZE - ELECTROSOULS。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7720843198582623531
  出处: https://www.iesdouyin.com/share/video/7721212366020496678
- 视频 7720886245986962707: 2026 年中国回到二战前夜推演, 文案写明用 ELECTROSOULS 逐帧卡点。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7720886245986962707
- 视频 7721226679527679419: 1940 年苏联架空历史, 片尾署名配乐 Hardx / NX!ZE《ELECTROSOULS》(纯器乐版); ASR 复核署名存在。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7721226679527679419
- 视频 7717971844518886555 与 7718349788757155749: 前者以「如果轴心国赢了」架空主题挂 ELECTROSOULS, 后者以古巴导弹危机, 丧尸病毒等架空情景合集挂 ELECTROSOULS (Slowed)。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7717971844518886555
  出处: https://www.iesdouyin.com/share/video/7718349788757155749

### 3.2 按发布时间排序的走红节奏

- 2026-04-17: EP 在音乐平台上线, 含 6 个版本。[工具事实]
  出处: https://www.shazam.com/song/1893440562/electrosouls
- 2026-10-27 至 2026-11-02: 哔哩哔哩出现多支搬运, 标签已使用「墨水游戏の小曲」称呼该曲; 检索到最早一支为 2026-10-30 22:00。[工具事实]
  出处: https://www.bilibili.com/video/BV1N7xq62ESm/
  出处: https://www.bilibili.com/video/BV11E4F65Euq/
  出处: https://www.bilibili.com/video/BV1jyxu6sEyA/
- 2026-11-06: 抖音出现两支单曲推荐, 一支打冷门 hardtekk 标签 (34124 赞), 一支挂「墨水游戏の小曲」别称。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7704998245797904037
  出处: https://www.iesdouyin.com/share/video/7705067963715764842
- 2026-11-13 至 2026-11-20: 抖音音乐向内容放量, 单支最高 90993 赞; 别称稳定为「墨水游戏の小曲」。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7707665308962635882
  出处: https://www.iesdouyin.com/share/video/7707824975750663466
  出处: https://www.iesdouyin.com/share/video/7710230346093098048
- 2026-12-05: 降调版以「帷幕拉开, 准备迎接对峙」的对峙感文案传播, 18301 赞。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7715740628759636401
- 2026-12-11: 出现「如果轴心国赢了」这类架空推演标题配曲; 12-12 出现架空情景合集配 Slowed 版。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7717971844518886555
  出处: https://www.iesdouyin.com/share/video/7718349788757155749
- 2026-12-13: 「假如这一切都没发生」slogan 与 ELECTROSOULS (Slowed) 组合的视频爆量, 27458 赞, 1117 评; 同日另有一支同 slogan 配曲视频。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7718457815560129683
  出处: https://www.iesdouyin.com/share/video/7718721629069131442
- 2026-12-14: 标题直接写「假如の小曲」并指明 ELECTROSOULS (SLOWED); 同日拿破仑架空推演标注该曲配乐。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7718984668250457704
  出处: https://www.iesdouyin.com/share/video/7719100456793918756
- 2026-12-19 至 2026-12-20: 多条架空推演视频在标题或片尾明确署名配乐为 Hardx/NX!ZE 的 ELECTROSOULS, 题材覆盖美国联邦消失, 中国回到二战前夜, 1940 年苏联等。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7720843198582623531
  出处: https://www.iesdouyin.com/share/video/7720886245986962707
  出处: https://www.iesdouyin.com/share/video/7721212366020496678
  出处: https://www.iesdouyin.com/share/video/7721226679527679419

### 3.3 「假如の小曲」叫法的出处与边界

- 检索范围内, 抖音首次把「假如の小曲」与 ELECTROSOULS 对应起来的是 2026-12-14 10:42 发布的视频 7718984668250457704。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7718984668250457704
- 该叫法并非 ELECTROSOULS 专属: 哔哩哔哩存在一支标题为[假如の小曲]|《Unhappy》|「假如这一切都没发生」的视频, 配曲是 Unhappy 而非 ELECTROSOULS, 同样使用「假如这一切都没发生」这句 slogan。[工具事实]
  出处: https://m.bilibili.com/video/BV1ojuc6XEVn
- 由此可见, 「X の小曲」是平台常见的昵称格式, 「假如の小曲」随 slogan 和情绪氛围被套用到不同曲目上; 在抖音 ELECTROSOULS 这一支语境里, 它指代的是该曲的 Slowed/降调版本。[推断]

## 四、绑定原因分析(全部为推断)

以下条目均为基于上文事实的解释, 未作为平台官方结论。

- 节奏卡点适配: 该曲为 BPM 127 量级的电子硬曲, 低鼓与合成器持续向前推进, 适合地图线条, 战情节点, 装备图鉴等画面按节拍逐帧切换; 架空推演视频普遍采用「字幕 + 音乐卡点 + 程序化地图」的形式, 对节拍稳定性要求高。[推断] 依据: 7721226679527679419 文案自述无旁白, 纯字幕 + 音乐卡点; 7720886245986962707 文案自述逐帧卡点; Shazam 标注 BPM 127。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7721226679527679419
  出处: https://www.iesdouyin.com/share/video/7720886245986962707
  出处: https://www.shazam.com/song/1893440562/electrosouls
- 情绪结构契合: 曲子采用蓄力, 抽离, 再爆发的落差结构, 第二次回归时低鼓与合成器同时兑现, 听感上紧张感与史诗感叠加; 这与「假如, 万一」类推演的悬念基调一致, 容易支撑旁白字幕的情绪起伏。[推断] 依据: 7717971844518886555 文案对「预判兑现 + 落差奖励」「蓄力-释放-再蓄力」的拆解。[工具事实]
  出处: https://www.iesdouyin.com/share/video/7717971844518886555
- 纯器乐便于叠解说: 该曲在平台归类为纯音乐, 人声切片占比低, 不会压住字幕和旁白; 架空推演视频信息密度高, 需要背景乐让出语音频段。[推断] 依据: 酷狗 EP 标注纯音乐; 7721226679527679419 标注纯器乐版。[工具事实]
  出处: http://www2.kugou.kugou.com/yueku/v9/album/single/183639882-91.html
  出处: https://www.iesdouyin.com/share/video/7721226679527679419
- 版本供给充足, 便于二创挂同款: 同一 EP 提供原版, Slowed, Ultra Slowed, Sped Up, Best Part 等多版本, 创作者可按画面节奏选择; 音乐库收录后, 架空推演视频可直接复用同款音乐, 降低配乐选择成本。[推断] 依据: 酷狗与 Shazam 的曲目列表。[工具事实]
  出处: http://www2.kugou.kugou.com/yueku/v9/album/single/183639882-91.html
  出处: https://www.shazam.com/song/1893440562/electrosouls
- 算法流量复用路径: 该曲先以音乐向内容在 11 月积累热度 (单支最高 9 万余赞), 架空推演创作者随后复用热门同款音乐获取初始分发; 反过来, 大量架空题材挂同一首曲, 又强化了曲目标签与题材之间的关联, 形成互相强化的循环。[推断] 依据: 3.2 节时间线中音乐向样本在前, 架空署名样本集中在 12 月中旬之后。[工具事实]
- 别称迁移路径: 该曲先在 B 站和抖音被叫做「墨水游戏の小曲」, 进入架空推演语境后, 沿用「X の小曲」格式改名「假如の小曲」; 因为格式是通用的, 其他曲目也能被套上同一个叫法, 所以检索时不能仅凭「假如の小曲」判定曲目。[推断] 依据: 3.3 节 Unhappy 对照样本。[工具事实]
  出处: https://m.bilibili.com/video/BV1ojuc6XEVn

## 五、未确认事项与检索边界

- 本地资产 agent-video-driver/templates/whatif/bgm/electrosouls.mp3 对应 EP 的哪一版本, 标签内未写明; 240.039 秒时长与检索到的 140 至 164 秒视频切片不一致, 不能判定为完整版或某一 slowed 版本。[工具事实]
- 2.2 节对照样本是否实际使用 ELECTROSOULS, 检索结果无法证实; 未抽取这些视频的音频做声纹比对。[工具事实]
- 检索工具受内容可检索性限制, 样本不代表全部使用该曲的视频; 未检索到更早的绑定样本, 不等于绑定关系在此之前不存在。[工具事实]
- 平台页面未提供各版本单曲时长; 如需精确版本判定, 需结合音乐平台原曲或音频指纹比对。[工具事实]
