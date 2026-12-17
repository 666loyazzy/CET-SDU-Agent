import type { Adventure } from './types'

export const orbit: Adventure = {
  id: 'orbit',
  title: '环月快递',
  role: '环月邮船调度员',
  intro: '诺拉第一次在月球过生日，爸爸从地球寄来的礼物却飘出了邮袋，落进一只绕月巡游的漂流筐。调度「纸鸢号」追上它，赶在吹蜡烛前送到她手里。',
  ending: '诺拉捧起小盒。窗外是寂静的月面，屋里却落起了故乡的雨。她吹灭蜡烛，给爸爸录了一封回信，第一声就是她的笑。',
  difficulty: 3,
  stages: [
    {
      title: '飘出邮袋的礼物',
      task: '从舷窗里圈出诺拉的包裹。',
      speaker: '爸爸和打包员的通话',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'I remember putting a silver lid on the birthday box. Did you tie it with the same blue ribbon as the books?',
          'I ran out of blue after wrapping the books. Orange was the only color left for your daughter’s present.'
        ],
        options: ['金盖蓝带', '银盖蓝带', '银盖橙带', '金盖橙带'],
        answer: [2],
        hint: '爸爸记得盒盖的颜色。打包员说哪种丝带用完了？',
        why: '银盖没有换，蓝带包完书就用尽了。舷窗里那只银盖橙带盒正滑进漂流筐。',
        words: { lid: '盒盖', ribbon: '丝带', wrapping: '包装' }
      },
      cet6: {
        lines: [
          'My receipt describes a silver lid and an orange ribbon. Is that still accurate for the parcel addressed to Nora?',
          'Only the ribbon entry is accurate for the books. Your daughter’s gift has the opposite ribbon color. Both boxes received gold lids when the supply of silver ones ran out.'
        ],
        options: ['金盖蓝带', '银盖蓝带', '银盖橙带', '金盖橙带'],
        answer: [0],
        hint: '先确认收据上哪一项属于书，再分别判断礼物的丝带和两只盒盖。',
        why: '橙带属于书，礼物用另一种蓝带。银盖缺货后两盒都换了金盖，锁定金盖蓝带盒。',
        words: { receipt: '收据', accurate: '准确的', opposite: '相反的', supply: '库存' }
      }
    },
    {
      title: '临时巡游线',
      task: '在航线图上依次点出漂流筐离开起点后的三座停靠站。',
      speaker: '环月线路牌与当日通告',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'On the usual trip, baskets leave Garden, stop at Cloud, then Bell, and finish at Echo.',
          'Today the two middle stations trade places. The starting point and the final stop stay the same.'
        ],
        options: ['云朵站', '回声站', '花园站', '风铃站'],
        answer: [3, 0, 1],
        hint: '调换的是中途两站，别把起点排进去。',
        why: '从花园站出发，中途两站交换后是风铃、云朵，最后到回声。纸鸢号先把查询发到前两站。',
        words: { usual: '通常的', trade: '交换', final: '最后的' }
      },
      cet6: {
        lines: [
          'A souvenir map lists the outward service from Echo through Cloud and Bell to Garden. Our basket is on the return service, which normally retraces that route.',
          'A temporary arrangement requires the return service to visit the two intermediate stations in the same order as the outward service. Its destination remains unchanged.'
        ],
        options: ['云朵站', '回声站', '花园站', '风铃站'],
        answer: [0, 3, 1],
        hint: '先确定返程的起点和终点，再看中途站沿用的是哪个方向的顺序。',
        why: '返程从花园站回到回声站，临时沿用去程的云朵、风铃顺序。查询已发往两座中途站。',
        words: { outward: '去程的', retraces: '沿原路返回', intermediate: '中途的', destination: '目的地' }
      }
    },
    {
      title: '舷窗里的目击者',
      task: '接通两位亲眼看到盒子进入漂流筐的目击者。',
      speaker: '两站联合值班台',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'Did the cook and the painter both watch the box fall into the basket?',
          'The cook heard about it from the painter, who saw it happen. The singer saw only the empty bag.',
          'The pilot saw it from her window too.'
        ],
        options: ['厨师', '歌手', '画家', '飞行员'],
        answer: [2, 3],
        hint: '亲眼看见盒子落入筐里，和听别人讲、只看到空袋有区别。',
        why: '画家目击后才告诉厨师，飞行员也隔窗看到了。两人的描述都提到筐边那枚回声站邮戳。',
        words: { painter: '画家', empty: '空的', pilot: '飞行员' }
      },
      cet6: {
        lines: [
          'I have statements from the painter and the pilot. Should we put them through as eyewitnesses?',
          'Neither saw the transfer. The pilot repeated the singer’s account, while the painter arrived moments later.',
          'The singer watched the entire incident from the gallery. The cook independently described seeing the same thing through the kitchen window.'
        ],
        options: ['厨师', '歌手', '画家', '飞行员'],
        answer: [0, 1],
        hint: '有书面陈述的人未必在现场。找出转述的原始来源和独立证人。',
        why: '飞行员转述歌手的话，画家晚到。歌手和厨师从不同窗口目击，都认出了回声站的邮戳。',
        words: { statements: '陈述', eyewitnesses: '目击者', account: '叙述', independently: '独立地' }
      }
    },
    {
      title: '错时的邮戳',
      task: '用校准后的时间找出目击者说的那只筐，向回声站申请留筐。',
      speaker: '邮戳照片与回声站收件表',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'The stamp on the basket reads eight twenty. The clock that printed it was five minutes fast.',
          'Baskets reach Echo ten minutes after they are stamped. The numbers on the collection list show the actual arrival times.'
        ],
        options: ['08:15 的筐', '08:25 的筐', '08:30 的筐', '08:35 的筐'],
        answer: [1],
        hint: '钟走快了，实际盖戳时间要往前推。收件表记的是抵达时间。',
        why: '08:20 减去快的 5 分钟，再加途中 10 分钟。08:25 的筐里只剩一小段丝带，盒子又被转走了。',
        words: { stamp: '邮戳', printed: '打印', actual: '实际的', arrival: '抵达' }
      },
      cet6: {
        lines: [
          'The stamp reads eight twenty. At eight sharp by station time, the stamping clock still read seven fifty. Its error remained constant.',
          'Echo usually logs a basket twelve minutes after stamping. Today a direct service has shortened that interval by seven minutes. All entries use station time.'
        ],
        options: ['08:15 的筐', '08:25 的筐', '08:30 的筐', '08:35 的筐'],
        answer: [3],
        hint: '先比较两只钟。shortened by 表示减少了多少，和减少到多少不同。',
        why: '盖戳钟慢 10 分钟，实际盖戳时间是 08:30。直达耗时 12 减 7，08:35 的筐里只留下了一截丝带。',
        words: { constant: '恒定的', direct: '直达的', interval: '时间间隔', entries: '记录条目' }
      }
    },
    {
      title: '搭便车的小盒',
      task: '按时间先后标出盒子离开漂流筐后经过的三个地点。',
      speaker: '回声站搬运员的口述',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'I took the loose box straight to the lost property desk. A girl there put it on a flower cart.',
          'The cart passed the bakery without stopping. It left the box in the glass hall before going back for more flowers.'
        ],
        options: ['面包房', '玻璃大厅', '失物台', '花车'],
        answer: [2, 3, 1],
        hint: '从取出盒子开始追踪。花车在面包房有没有停下来交货？',
        why: '失物台接手后装上花车，面包房只是路过，盒子最后卸在玻璃大厅。大厅里正在办生日邮展。',
        words: { loose: '未固定的', cart: '手推车', bakery: '面包房' }
      },
      cet6: {
        lines: [
          'The delivery sheet has the lost property desk down as the first stop, but the clerk there merely signed for the box remotely.',
          'I handed it directly from the basket to the bakery. Their assistant put it on the flower cart, which made no further deliveries until it reached the glass hall.'
        ],
        options: ['面包房', '玻璃大厅', '失物台', '花车'],
        answer: [0, 3, 1],
        hint: '只追踪盒子的实际位置。远程签字是否意味着盒子到过失物台？',
        why: '失物台只远程签收。盒子从面包房上花车，再送到玻璃大厅，成了生日邮展的一份神秘展品。',
        words: { merely: '仅仅', remotely: '远程地', assistant: '助手', deliveries: '递送' }
      }
    },
    {
      title: '生日邮展',
      task: '从展柜取出两张属于诺拉礼物的声音卡。',
      speaker: '爸爸的装箱单与展柜图例',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'My present contains the sounds of our garden in the rain and the little bell above the door. Each sound has a picture on its card.',
          'A leaf stands for rain. A key marks the bell. A cloud means wind and a house means voices.'
        ],
        options: ['云朵卡', '钥匙卡', '房屋卡', '树叶卡'],
        answer: [1, 3],
        hint: '先找出爸爸录下的两种声音，再用展柜图例反查卡面。',
        why: '雨声印在树叶卡上，门铃印在钥匙卡上。盒底还有爸爸单独留给诺拉的一段话。',
        words: { contains: '包含', stands: '代表', marks: '标记' }
      },
      cet6: {
        lines: [
          'The catalogue originally paired the garden rain with a leaf, the doorbell with a key, the wind with a cloud and a conversation with a house.',
          'Before the exhibition, the leaf and cloud labels were exchanged. The other two labels were also interchanged.',
          'Nora’s father requested the recordings of rain and the bell for his gift.'
        ],
        options: ['云朵卡', '钥匙卡', '房屋卡', '树叶卡'],
        answer: [0, 2],
        hint: '目录写的是展览前的对应关系。两对图标都发生了交换。',
        why: '交换后雨声对应云朵，门铃对应房屋。这两张声音卡恰好嵌进盒底那段语音的两侧。',
        words: { catalogue: '目录', exhibition: '展览', interchanged: '相互调换', recordings: '录音' }
      }
    },
    {
      title: '重复的留言',
      task: '保留爸爸亲口录下的原始留言，送进礼盒的第三条音轨。',
      speaker: '展馆录音师的回电',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'There are four copies of the birthday message. The original starts with a cough. At the end you can hear the family dog.',
          'The shorter versions are missing one or both of those sounds. Keep the whole recording for Nora.'
        ],
        options: ['咳嗽开头，犬吠结尾', '咳嗽开头，安静结尾', '音乐开头，犬吠结尾', '音乐开头，安静结尾'],
        answer: [0],
        hint: '原声开头和结尾各有一个没有剪掉的小动静。',
        why: '爸爸清了清嗓子才开始说话，录完还有小狗叫。原始留言归位，礼盒上的第三颗星亮了。',
        words: { original: '原始版本', cough: '咳嗽声', versions: '版本' }
      },
      cet6: {
        lines: [
          'Did the family dog spoil the original birthday greeting? I remember hearing it bark just as the music faded.',
          'That was an edited version. The dog was added afterwards, as was the cough you hear on two of the tracks.',
          'So the unedited greeting begins with music and ends in silence. I will keep that one.'
        ],
        options: ['咳嗽开头，犬吠结尾', '咳嗽开头，安静结尾', '音乐开头，犬吠结尾', '音乐开头，安静结尾'],
        answer: [3],
        hint: '区分原始留言与后期加入的声音，留意 as was 的并列关系。',
        why: '犬吠和咳嗽都是后加的。保留音乐开头、安静结尾的原声，第三条音轨已经就位。',
        words: { greeting: '问候语', faded: '渐弱', edited: '经过剪辑的', silence: '寂静' }
      }
    },
    {
      title: '最后两枚邮票',
      task: '为礼盒组合两枚邮票，付清邮资并满足投递要求。',
      speaker: '环月邮资表和会员权益',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'A small parcel costs nine stars. Nora’s birthday ticket takes one star off the price.',
          'To deliver it in person, use exactly two stamps, including a moon. The six-star stamp has already been used.'
        ],
        options: ['月亮 2 星', '月亮 3 星', '彗星 5 星', '太阳 6 星', '星云 4 星'],
        answer: [1, 2],
        hint: '先扣除生日券，再排除已用过的邮票。至少一张要有月亮。',
        why: '折后需付 8 星。6 星邮票已用过，月亮 3 星加彗星 5 星正好，礼盒转入亲手投递队列。',
        words: { parcel: '包裹', stamps: '邮票', deliver: '投递' }
      },
      cet6: {
        lines: [
          'The standard charge of twelve stars includes a three-star fee for personal delivery. Family members are exempt from that fee, but their birthday discount cannot be combined with the exemption.',
          'Nora’s family has claimed the exemption. Use two stamps, excluding the commemorative moon series, which expired last week.'
        ],
        options: ['月亮 2 星', '月亮 3 星', '彗星 5 星', '太阳 6 星', '星云 4 星'],
        answer: [2, 4],
        hint: '已减免的费用包含在原价里。月亮系列过期，生日优惠也不能叠加。',
        why: '12 星减去 3 星，需付 9 星。月亮系列过期，只能组合彗星 5 星和星云 4 星。',
        words: { charge: '收费', exempt: '获豁免的', combined: '合并使用', expired: '过期了' }
      }
    },
    {
      title: '烛光在哪扇窗',
      task: '根据最新留言，在月面旅馆点亮诺拉所在的窗户。',
      speaker: '生日会主持人和前台的通话',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'The party was going to be upstairs in the east room. Has Nora gone up already?',
          'The children are still downstairs. We moved the party to the room directly below the one on the invitation.',
          'I will send the gift there now.'
        ],
        options: ['上层东窗', '下层西窗', '下层东窗', '上层西窗'],
        answer: [2],
        hint: '以请柬上的房间为起点，只改变楼层。',
        why: '上层东室的正下方是下层东室。诺拉在窗边看见了纸鸢号，马上跑来接盒子。',
        words: { upstairs: '在楼上', downstairs: '在楼下', directly: '正好', invitation: '请柬' }
      },
      cet6: {
        lines: [
          'An earlier announcement placed the party in the lower west room. I have since been told the children moved across the corridor to the east side.',
          'That was the rehearsal group. Nora’s guests stayed on the original side of the building but exchanged floors with the choir, who had been upstairs.'
        ],
        options: ['上层东窗', '下层西窗', '下层东窗', '上层西窗'],
        answer: [3],
        hint: '穿过走廊的是排练组。生日会客人保留了原来的方向，交换的是楼层。',
        why: '诺拉的客人一直在西侧，与原先在楼上的合唱团交换后到了上层西室。窗边有人向邮船招手。',
        words: { corridor: '走廊', rehearsal: '排练', exchanged: '交换了', choir: '合唱团' }
      }
    },
    {
      title: '把地球寄给你',
      task: '按爸爸的要求给礼盒的三条音轨排序，再送到诺拉手里。',
      speaker: '爸爸留给调度员的最后一封语音信',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Let Nora hear the garden rain first. She always ran home when the rain started.',
          'Put the doorbell just before my birthday message. Please leave out the station music. I want her to feel she has opened our front door.'
        ],
        options: ['爸爸的留言', '车站音乐', '门铃声', '花园雨声'],
        answer: [3, 2, 0],
        hint: '先听到下雨，再跑回家按门铃。门铃之后紧跟哪一段？',
        why: '花园雨声、门铃、爸爸的留言依次接通。按下播放键，诺拉像小时候那样跑回了家。',
        words: { garden: '花园', doorbell: '门铃', message: '留言' }
      },
      cet6: {
        lines: [
          'My first draft had the rain at the beginning and my greeting at the end, with the doorbell between them. I have reconsidered that arrangement.',
          'Move the bell to the very beginning. Let my voice follow immediately, leaving the garden recording to play as Nora blows out her candles. Omit the station music entirely.'
        ],
        options: ['爸爸的留言', '车站音乐', '门铃声', '花园雨声'],
        answer: [2, 0, 3],
        hint: '第一句只是初稿。留意修改后放在开头、紧跟其后以及吹蜡烛时的声音。',
        why: '门铃先响，爸爸的声音随即传来，最后是陪诺拉吹蜡烛的花园雨声。礼物终于送达。',
        words: { draft: '初稿', reconsidered: '重新考虑了', immediately: '立即', omit: '省去' }
      }
    }
  ]
}
