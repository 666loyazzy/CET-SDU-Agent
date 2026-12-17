import type { Adventure } from './types'

export const cinema: Adventure = {
  id: 'cinema',
  title: '银幕外的风',
  role: '露天影院剪辑师',
  difficulty: 2,
  intro:
    '今晚，旧球场将重映五十年前的默片《借一阵风》。女孩刚掏出一只线轴，画面就断了。趁天还没黑，翻找旧胶片，听听当年扮演女孩的演员怎么说。',
  ending:
    '银幕上的女孩鞠了一躬。一只鲜红的风筝从白幕后升起，越过了银幕的上沿。第一排，满头白发的女主演把线轴递给了身边的小女孩。你终于明白，为什么最后一段胶片是透明的。',
  stages: [
    {
      title: '四只旧片盒',
      task: '从放映室的柜子里找出装着原版结尾的片盒。',
      speaker: '放映员的日记与片库登记卡',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'The can holding the original ending rolled down the aisle when I dropped it. The square cans stayed on the shelf.',
          'I painted a star on the original lid. For the spare copy, I cut a star into the metal instead.'
        ],
        options: [
          '方盒 · 画上去的星',
          '圆盒 · 刻进去的星',
          '圆盒 · 画上去的星',
          '方盒 · 刻进去的星'
        ],
        answer: [2],
        hint: '想想什么形状的片盒滚下了过道，再区分画上去和刻进去的星星。',
        why: '方盒都留在架上，滚下去的是圆盒。原版盒盖上的星星是画的。揭开盖子，四条短胶片滑到了桌上。',
        words: { original: '原版的', aisle: '座位间的过道', lid: '盖子', spare: '备用的' }
      },
      cet6: {
        lines: [
          'Whenever we replaced a damaged lid, we copied its star in white paint. The original stars were carved into the metal.',
          'An early report suggests a round can because the final reel rolled down the aisle.',
          'The projectionist later clarified that the reel had come loose. Its square container never moved, and the original lid survived.'
        ],
        options: [
          '方盒 · 画上去的星',
          '圆盒 · 刻进去的星',
          '圆盒 · 画上去的星',
          '方盒 · 刻进去的星'
        ],
        answer: [3],
        hint: '后来澄清的关键是滚下去的究竟是胶片卷还是片盒。再查原装盖子的标记。',
        why: '滚下去的是脱落的胶片卷，方盒一直没动。原盖仍在，星星应当是刻的。盒底藏着四条散开的胶片。',
        words: { carved: '刻出的', reel: '一卷胶片', clarified: '澄清了', container: '容器，片盒' }
      }
    },
    {
      title: '风起的那一刻',
      task: '只取正片用过的三个镜头，按银幕上的先后接好。',
      speaker: '采访人和女主演的口述录音',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Did the laundry start moving before your hat blew away?',
          'No. The leaves moved first. Then I lost my hat. Only then did the sheets on the line fill with wind.',
          'That explains why the curtains appear only in the rehearsal notes.'
        ],
        options: ['床单鼓起', '帽子飞走', '树叶晃动', '窗帘飘动'],
        answer: [2, 1, 0],
        hint: '第一句是提问。听清演员的纠正，以及最后提到的排练镜头。',
        why: '树叶先动，帽子接着飞走，晾衣绳上的床单最后鼓起。窗帘只在排练时出现。风来了，女孩握紧了线轴。',
        words: { laundry: '晾晒的衣物', sheets: '床单', rehearsal: '排练' }
      },
      cet6: {
        lines: [
          'I found the first editing plan. Leaves shaking, your hat blowing away, sheets rising. Was that the order on screen?',
          'Only the middle shot kept its original position. The director swapped the other two just before the opening.',
          'So the clip of the curtains goes back in the rehearsal box.'
        ],
        options: ['床单鼓起', '帽子飞走', '树叶晃动', '窗帘飘动'],
        answer: [0, 1, 2],
        hint: '记下采访人读的初稿，保留中间那格，再应用导演在首映前的修改。',
        why: '帽子飞走仍在中间，首尾互换后，床单先鼓起，树叶最后晃动。你把排练片收好，接下来要接上女孩的手部特写。',
        words: { editing: '剪辑', shot: '镜头', swapped: '互换了', clip: '影片片段' }
      }
    },
    {
      title: '一根线的破绽',
      task: '找出午后由女主演本人拍摄的两个手部特写。',
      speaker: '服装记录和道具师的场记',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'The girl wore striped sleeves all day. A helper in plain white sleeves stood in for her in some shots.',
          'The string broke at lunch. I tied the ends together, and the knot stayed in every afternoon shot.'
        ],
        options: [
          '条纹袖卷线 · 有结',
          '条纹袖放线 · 无结',
          '白袖卷线 · 有结',
          '条纹袖放线 · 有结',
          '白袖放线 · 有结'
        ],
        answer: [0, 3],
        hint: '袖子能辨认演员，线上的变化能辨认拍摄时段。两个条件缺一不可。',
        why: '条纹袖属于女主演，午饭后线上才有结。你把有结的条纹袖卷线和放线镜头接在一起，接缝里掉出了一张字幕卡。',
        words: { striped: '有条纹的', sleeves: '衣袖', string: '细线', knot: '绳结' }
      },
      cet6: {
        lines: [
          'The morning costume notes say stripes. At lunch the director lent the girl a plain white shirt because her striped one was soaked. Her double kept the stripes.',
          'We considered replacing the broken string during the same break. Instead, we tied the ends together and left the knot visible throughout the afternoon.'
        ],
        options: [
          '条纹袖卷线 · 有结',
          '条纹袖放线 · 无结',
          '白袖卷线 · 有结',
          '条纹袖放线 · 有结',
          '白袖放线 · 有结'
        ],
        answer: [2, 4],
        hint: '午后谁还穿着条纹衣服？道具师考虑过的方案和实际做法也有差别。',
        why: '午后女主演换了白衬衫，替身保留条纹衣。断线打了结继续用。两段白袖有结的特写拼在一起，露出一张字幕卡。',
        words: { costume: '戏服', soaked: '湿透的', double: '替身演员', visible: '看得见的' }
      }
    },
    {
      title: '消失的字幕',
      task: '把写着「借一阵风」的字幕卡插回正确的剪辑点。',
      speaker: '剪辑师与女主演的看片录音',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'You offer the string, a hand takes it, and you bow. Should I put the words before all three actions?',
          'The other hand was already holding the string when the words appeared. You saw me bow the moment they disappeared.'
        ],
        options: ['递线前', '递线与接线之间', '接线与鞠躬之间', '鞠躬后'],
        answer: [2],
        hint: '字幕出现时，另一只手有没有接到线？字幕消失后紧接着是什么动作？',
        why: '字幕出现时另一只手已经接到线，字幕一消失女孩就鞠躬。再往后，胶片上竟没有图像。',
        words: { offer: '递出', bow: '鞠躬', appeared: '出现了', disappeared: '消失了' }
      },
      cet6: {
        lines: [
          'I remember the audience reading the title, then seeing you offer the string, somebody taking it, and finally your bow. Did I get that right?',
          'The gestures are in the correct order, but you missed the pause. I held the string out for what felt like ages. The title filled that gap. As soon as the picture returned, somebody took the string.'
        ],
        options: ['递线前', '递线与接线之间', '接线与鞠躬之间', '鞠躬后'],
        answer: [1],
        hint: '演员只认可了动作顺序。听她说字幕填补了哪个停顿。',
        why: '女孩伸手递线后等了许久，字幕填在这段停顿里，画面恢复时另一只手才接走线。鞠躬之后只剩一段透明胶片。',
        words: { gestures: '手势，动作', pause: '停顿', gap: '间隔', audience: '观众' }
      }
    },
    {
      title: '白幕上的影子',
      task: '透明胶片要配现场影戏。按首映顺序将三个影偶摆上台。',
      speaker: '首映场提示单与幕后批注',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'Leave the film clear for the shadow show. We replaced the tree with a cloud before the first show.',
          'A bird flies across the screen just as the cloud disappears. Only the shadow of a waving hand comes after the bird.'
        ],
        options: ['挥动的手', '树', '云', '飞鸟'],
        answer: [2, 3, 0],
        hint: '先排除被换掉的影偶。云消失的一刻，哪个影子飞进来？',
        why: '云替换了树，云散时飞鸟掠过，手影最后挥动。手影的背面还贴着一张纸条，叫你去找当年的钢琴师。',
        words: { shadow: '影子', replaced: '替换了', screen: '银幕', waving: '挥动的' }
      },
      cet6: {
        lines: [
          'The director crossed out the tree and substituted a cloud. On opening night, however, the paper cloud tore and the original tree was brought back.',
          'The bird cast the last shadow. It flew from the branches of the tree, which appeared immediately after the hand had waved.'
        ],
        options: ['挥动的手', '树', '云', '飞鸟'],
        answer: [0, 1, 3],
        hint: '批注记录了两次更换。以首映当晚实际用的影偶为准，再追溯飞鸟从哪里飞出。',
        why: '纸云破了，树重新上场。手挥过后树影出现，飞鸟从树枝间飞出收尾。树影底座里夹着一张钢琴师的便条。',
        words: { substituted: '换用了', tore: '撕破了', branches: '树枝', immediately: '紧接着' }
      }
    },
    {
      title: '银幕以外',
      task: '听完最终确认的口令，依次触发三个现场动作，完成重映。',
      speaker: '钢琴师与女主演的彩排对话',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Should I ring the bell at the end of the music?',
          'Leave the bell alone. I will wave while you are still playing. The kite goes up after your last note.',
          'Then I will watch for your wave as I play.'
        ],
        options: ['敲响铃铛', '奏完最后一音', '女主演挥手', '升起风筝'],
        answer: [2, 1, 3],
        hint: '有一个动作被取消了。听清挥手和放飞分别发生在音乐结束之前还是之后。',
        why: '铃铛不用响。女主演在乐声中挥手，钢琴最后一个音落下，你让风筝升空。',
        words: { bell: '铃铛', wave: '挥手', kite: '风筝', note: '音符' }
      },
      cet6: {
        lines: [
          'The old recording ends with a bell. I thought the kite went up before I finished playing. Should the crew still wait for your wave?',
          'Forget the wave. My hands will be full of string. Once the piano falls silent, ring the bell. That is the cue to send the kite up.',
          'Good. I will keep the bell beside the piano.'
        ],
        options: ['敲响铃铛', '奏完最后一音', '女主演挥手', '升起风筝'],
        answer: [1, 0, 3],
        hint: '别只听旧录音里的顺序。女主演腾不出手，新的放飞信号是什么？',
        why: '女主演双手都要握线。钢琴停下，琴师敲铃，你听见铃声便放飞风筝。',
        words: { recording: '录音', crew: '工作人员', silent: '无声的', cue: '行动信号' }
      }
    }
  ]
}
