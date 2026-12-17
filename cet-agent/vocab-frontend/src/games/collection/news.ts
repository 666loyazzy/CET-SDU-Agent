import type { Adventure } from './types'

export const news: Adventure = {
  id: 'news',
  title: '零点编辑部',
  role: '电台夜班主编',
  difficulty: 3,
  intro:
    '23 点 20 分，一张配文为「市图书馆的最后一夜」的熄灯照传遍梧桐市。零点快到了，一群刚下夜班的听众打来电话，今晚还能去哪儿读书？',
  ending:
    '零点快讯播完，热线里传来一声熟悉的车铃。听众压低声音说「我找到座位了，旁边那位已经读完一章啦。」你摘下耳机，把那张熄灯照换成了满车的灯光。',
  stages: [
    {
      title: '谁按下快门',
      task: '沿转载记录找到亲自拍照的人，拨通电话索取原片。',
      speaker: '报社回函与转发记录',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'The City Post got the picture from the campus paper. Its editor says a bus driver sent it in.',
          'The driver wrote that he took the photo through his bus window. He still has the original on his phone.'
        ],
        options: ['市报记者', '校报编辑', '公交司机', '书店店主'],
        answer: [2],
        hint: '从市报往回追，谁能说清拍摄位置，还留着原片？',
        why: '市报从校报拿图，校报又从司机手里拿图。司机拍的原片右边，露出半辆黄色巴士。',
        words: { campus: '校园', editor: '编辑', original: '原件，原片' }
      },
      cet6: {
        lines: [
          'The campus paper credits a photographer at the City Post. His editor admits that he merely cropped a copy supplied by a bus driver.',
          'The driver had forwarded an image from a bookseller who took it from her shop window. She alone retained the full frame and its location data.'
        ],
        options: ['市报摄影师', '校报编辑', '公交司机', '书店店主'],
        answer: [3],
        hint: '把署名、裁图、转发和实际拍摄四个动作分别对应到人。',
        why: '摄影师只裁了图，司机只转发过。店主保留了完整画面，裁掉的部分有半辆黄色巴士。',
        words: {
          credits: '将作品署名给',
          cropped: '裁剪了图片',
          forwarded: '转发了',
          retained: '保留了'
        }
      }
    },
    {
      title: '耳闻与目击',
      task: '从拍摄者的电话里剪出两条亲眼所见的事实。',
      speaker: '值班记者与拍摄者',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'What did you see for yourself outside the library? What did you only hear about?',
          'I saw a yellow bus arrive and two people carry books onto it. A guard told me the doors were locked. I guessed the bus was leaving town.'
        ],
        options: ['黄车驶到馆外', '主馆大门已锁', '黄车要驶出城', '两人搬书上车'],
        answer: [0, 3],
        hint: '听清 I saw 管到哪儿，再留意保安说的话和拍摄者自己的猜测。',
        why: '车到馆外和搬书上车都有目击证词。锁门是保安转述，出城是猜测。你让记者去调馆外录像。',
        words: { guard: '保安', locked: '锁上的', guessed: '猜测' }
      },
      cet6: {
        lines: [
          'The paper claims you watched the staff load the bus. What can you personally confirm from your shop window?',
          'When I returned, it was already parked. I saw the driver unfold a ramp and a passenger in a wheelchair roll aboard. A guard mentioned the books. I assumed the bus had come from the depot.'
        ],
        options: ['员工搬书上车', '司机展开斜坡板', '轮椅乘客上车', '黄车从车场开来'],
        answer: [1, 2],
        hint: '开头是记者复述报纸的说法。店主回到窗边时，车处于什么状态？',
        why: '店主回来时车已停好。她看见司机放坡板、乘客上车，书的消息来自保安，车辆来处只是推测。你调出馆外录像。',
        words: {
          confirm: '证实',
          unfold: '展开',
          aboard: '上车',
          assumed: '想当然地认为'
        }
      }
    },
    {
      title: '错位的时间戳',
      task: '以电台时钟为准，把三段现场素材从早到晚排上时间线。',
      speaker: '馆外录像与电台收音日志',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'The library camera runs five minutes fast. It shows the main lights going out at eleven ten and the bus door opening at eleven eighteen.',
          'Our reporter recorded the bell at eleven oh nine by the studio clock. That clock is correct.'
        ],
        options: ['车门打开', '主馆熄灯', '车铃响起'],
        answer: [1, 2, 0],
        hint: '只把录像上的两个时间往前调五分钟，电台记录保持原样。',
        why: '23:05 主馆熄灯，23:09 铃响，23:13 车门打开。熄灯后仍有人上车，记者追到了车门口。',
        words: { fast: '钟表走得快的', recorded: '录下了', studio: '播音室' }
      },
      cet6: {
        lines: [
          'At eleven sharp by our studio clock, the library camera displayed ten fifty-four. The discrepancy remained constant throughout the evening.',
          'The camera placed the opening of the bus door at eleven oh two and the main lights going out at eleven oh nine.',
          'Our sound desk logged the bell at eleven twelve using studio time.'
        ],
        options: ['车门打开', '主馆熄灯', '车铃响起'],
        answer: [0, 2, 1],
        hint: '录像时钟比电台慢。找出偏差后，只校正带录像时间戳的事件。',
        why: '录像时间加六分钟。23:08 车门打开，23:12 铃响，23:15 主馆熄灯。车早就在等读者了，记者登车查访。',
        words: {
          displayed: '显示了',
          discrepancy: '差异，偏差',
          constant: '恒定的',
          logged: '登记，记录'
        }
      }
    },
    {
      title: '车上几把椅子',
      task: '给新闻稿填入阅览车的读者座位总数，已坐人的读者座位也算。',
      speaker: '随车记者与管理员',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'I counted twenty chairs in the photo. How many are for readers?',
          'Four are for the crew. We moved two of the remaining chairs to the front, then took three broken ones away.',
          'Good. I can give our listeners the correct number now.'
        ],
        options: ['11 座', '13 座', '16 座', '17 座'],
        answer: [1],
        hint: '移到前排的椅子还在车上。哪些椅子才需要扣除？',
        why: '20 把减去 4 把员工椅和 3 把坏椅，还剩 13 个读者座位。车内确实开放阅读，你接通了馆长办公室。',
        words: { crew: '车上工作人员', remaining: '剩余的', broken: '损坏的' }
      },
      cet6: {
        lines: [
          'The preview lists thirty seats, including five reserved for staff. Can I report a capacity of twenty-five readers?',
          'That estimate already excludes two damaged chairs. Three seats previously set aside for colleagues have since been released to readers, and four reading seats are occupied.',
          'Understood. We need the total, including the seats already in use.'
        ],
        options: ['24 座', '25 座', '26 座', '28 座'],
        answer: [3],
        hint: '分清已剔除的坏椅、后来转给读者的座位和目前的空位。',
        why: '最初的 25 座已扣掉坏椅，加上转给读者的 3 座，共 28 座。24 是空座数。你接通了馆长办公室。',
        words: {
          capacity: '可容纳的人数',
          excludes: '不包括',
          released: '腾出供人使用',
          occupied: '已有人使用的'
        }
      }
    },
    {
      title: '剪掉的后半句',
      task: '对照完整采访，保留两条有依据的馆方消息。',
      speaker: '馆长采访原带转写稿',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'The main building is closed for roof repairs. We plan to run the reading bus every night this week.',
          'Let me be clear. Only the first night is confirmed. The other nights depend on how many drivers we can find.'
        ],
        options: [
          '主馆因屋顶维修暂时关闭',
          '阅览车整周班次均已敲定',
          '阅览车仅首晚已确认',
          '市图书馆永久停办'
        ],
        answer: [0, 2],
        hint: '分开标记 plan 和 confirmed 后面的内容。',
        why: '主馆在修屋顶，阅览车只确认了首晚。你撤下「永久闭馆」的标题，改追今晚的停车地点。',
        words: { repairs: '维修', confirmed: '已确认的', depend: '取决于' }
      },
      cet6: {
        lines: [
          'The reading bus will remain in service throughout the month. That is the arrangement I requested in my letter to the board.',
          'What the board actually authorized covers just two nights. The roof repairs affect the study hall alone. The lending desk will open as usual tomorrow.'
        ],
        options: [
          '整座图书馆因维修关闭',
          '借书处明天照常开放',
          '阅览车整月运营已获准',
          '阅览车已获准运营两晚'
        ],
        answer: [1, 3],
        hint: '第一句话在信中是什么性质？再听清维修影响的具体区域。',
        why: '整月运营只写在申请信里，获批的是两晚。维修限于自习室，借书处明天照开。你撤下「全馆关闭」的标题。',
        words: {
          arrangement: '安排，方案',
          board: '理事会',
          authorized: '正式批准了',
          lending: '图书外借的'
        }
      }
    },
    {
      title: '哪一档能播',
      task: '位置快报每五分钟一次，选出最早能公布准确停车点的时段。',
      speaker: '值班制片人与外勤记者',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'We can name the exact stop once the sign is up and the library has called us. Have both things happened?',
          'Yes. The driver put up the sign at eleven thirty. The library finally called at eleven forty-two.'
        ],
        options: ['23:35', '23:40', '23:45', '23:50'],
        answer: [2],
        hint: '两件事都办妥后，找下一个整五分钟的播出时段。',
        why: '挂牌在 23:30，馆方到 23:42 才来电。你把位置快报推进 23:45 档，听众随即来问怎么走。',
        words: { exact: '确切的', sign: '站牌', finally: '终于' }
      },
      cet6: {
        lines: [
          'Wait for official publication of the route and confirmation from the library. The producer requested a photograph as well, but we can proceed without it.',
          'Confirmation came at eleven thirty-eight. A draft appeared at eleven thirty-two. The official notice replaced it at eleven forty-six. The photograph arrived at eleven fifty-three.'
        ],
        options: ['23:35', '23:40', '23:45', '23:50', '23:55'],
        answer: [3],
        hint: '草稿不算正式发布。区分硬性条件和制片人希望额外拿到的材料。',
        why: '馆方 23:38 确认，正式公告 23:46 发布，无须等照片。你在 23:50 报出站点，听众随即来问路线。',
        words: {
          publication: '发布，公布',
          confirmation: '确认',
          proceed: '继续进行',
          draft: '草案，初稿'
        }
      }
    },
    {
      title: '连线夜班听众',
      task: '从工厂出发，按步行顺序报出三处地标，最后一处是停车点。',
      speaker: '夜班听众与随车记者',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'I am leaving the factory now. Should I still go through the market to find the yellow bus?',
          'The market is shut. Walk past the bakery first. The bus is under the clock tower, just beyond the bridge.',
          'Great, I can see the bakery.'
        ],
        options: ['面包房', '集市', '钟楼', '桥'],
        answer: [0, 3, 2],
        hint: '先排除已经关门的地点。just beyond 表示刚过某处。',
        why: '经过面包房、过桥、到钟楼，黄车就在塔下。听众出发了，导播催你把路线剪进零点快讯。',
        words: { market: '集市', bakery: '面包房', beyond: '在……的另一边' }
      },
      cet6: {
        lines: [
          'An earlier bulletin sent us past the bakery, over the bridge and on to the clock tower. Does that route still hold?',
          'The bakery entrance has been sealed off for the night. The bus now stands by the bridge. Anyone leaving the factory should cross the market and pass the tower before reaching the vehicle.'
        ],
        options: ['面包房', '集市', '钟楼', '桥'],
        answer: [1, 2, 3],
        hint: '开头复述的是旧路线。先记下新终点，再听到达前会经过哪里。',
        why: '新路线穿过集市、经过钟楼，在桥边上车。你撤掉旧版指路录音，导播催你把新路线剪进零点快讯。',
        words: {
          bulletin: '新闻简报',
          entrance: '入口',
          sealed: '封闭了',
          vehicle: '车辆'
        }
      }
    },
    {
      title: '零点推子',
      task: '按播出顺序推上三段素材，遵守授权要求，时长刚好填满快讯。',
      speaker: '导播单与录音授权表',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'Open with our correction and close with directions to the bus. You have exactly thirty seconds for three clips.',
          'Use one sound from the street between them. A reader has asked us to keep her message private.'
        ],
        options: [
          '街头司机采访 · 10 秒',
          '更正口播 · 8 秒',
          '现场车铃 · 12 秒',
          '指路口播 · 10 秒',
          '读者留言 · 12 秒'
        ],
        answer: [1, 2, 3],
        hint: '先固定首尾，计算中间剩余秒数。两段一样长的素材里有一段没有授权。',
        why: '先更正传言，插入现场车铃，再播路线。8 加 12 加 10 正好 30 秒，读者的私人留言留在剪辑台上。',
        words: {
          correction: '更正消息',
          directions: '指路说明',
          clips: '音频片段',
          private: '私密的'
        }
      },
      cet6: {
        lines: [
          'The local forecast has taken five seconds from our original forty. Run the directions first and the correction last. The middle clip must have been recorded at the scene.',
          'The station library supplied the bell effect. A passenger withdrew permission to broadcast her message. The driver recorded his account beside the bus.'
        ],
        options: [
          '现场司机采访 · 14 秒',
          '更正口播 · 11 秒',
          '音效库车铃 · 14 秒',
          '指路口播 · 10 秒',
          '乘客留言 · 15 秒'
        ],
        answer: [3, 0, 1],
        hint: '先扣掉天气预报占用的时间。中间一段还必须有现场来源和播出许可。',
        why: '35 秒内先报路线，再放现场司机采访，最后更正传言。两段 14 秒素材里，音效库车铃缺少现场出处。',
        words: {
          forecast: '天气预报',
          scene: '事发现场',
          withdrew: '撤回了',
          permission: '许可，授权'
        }
      }
    }
  ]
}
