import type { Adventure } from './types'

export const museum: Adventure = {
  id: 'museum',
  title: '月光博物馆',
  role: '夜间策展人',
  difficulty: 2,
  intro: '午夜，博物馆将重演七十年前的灯影戏《月下归舟》。一张折成兔耳朵的匿名纸条提醒你，三块影板中有一块被换成了教学复制品。请在开幕前找回原件。',
  ending: '渡船驶过纸桥，银幕上忽然多了一位长耳朵的乘客。前排的白发观众举起泛黄的纸兔，笑着说：“纸条是我留的。上一次坐这条船，我才七岁。”你在首演照片里认出了她。',
  stages: [
    {
      title: '首演的底片',
      task: '根据两份回忆，挑出首演当晚的照片，挂在展厅入口。',
      speaker: '老观众的来信与摄影师日记',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'At the first public show, we held up paper rabbits as the boat passed. At rehearsal we had waved stars.',
          'The wall above the stage was still bare that night. We hung the clock there the following morning.'
        ],
        options: ['举纸兔，墙上有钟', '举纸星，墙上有钟', '举纸兔，墙上无钟', '举纸星，墙上无钟'],
        answer: [2],
        hint: '先区分彩排和首演的道具，再看挂钟是哪天装上的。',
        why: '首演时孩子举的是纸兔，挂钟第二天早上才装好。照片背面还画着放映架的三个插槽。',
        words: { rehearsal: '彩排', waved: '挥动', bare: '空无一物的' }
      },
      cet6: {
        lines: [
          'The children who attended the rehearsal waved paper stars. For the public premiere, we distributed rabbits instead, a tradition that lasted for years.',
          'The clock, absent from the rehearsal photographs, was installed on the morning of the premiere. From the second public performance onward, a curtain concealed it.'
        ],
        options: ['举纸兔，墙上有钟', '举纸星，墙上有钟', '举纸兔，墙上无钟', '举纸星，墙上无钟'],
        answer: [0],
        hint: '纸兔沿用了好几年。挂钟从哪一场开始被遮住？',
        why: '首演当天早上装好挂钟，第二场起又被帘子遮住。孩子举纸兔且能看见钟的只有首演照。照片背面有一张放映架草图。',
        words: { premiere: '首演', distributed: '分发了', absent: '未出现的', concealed: '遮住了' }
      }
    },
    {
      title: '三道影子',
      task: '从灯源向白幕依次插入三块影板，留下不用的道具。',
      speaker: '放映架草图与导演批注',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'The brass boat goes between the paper bridge and the glass moon. The clouds are painted directly on the screen.',
          'Keep the paper as far from the lamp as possible. The bridge must sit right next to the screen.'
        ],
        options: ['铜船', '纸桥', '玻璃月', '云朵'],
        answer: [2, 0, 1],
        hint: '先定中间的位置，再看哪块影板要远离灯源。',
        why: '铜船在中间，纸桥贴近白幕，玻璃月便最靠近灯源。云朵画在幕上。试映时，纸桥边缘少了几处细小的针孔光点。',
        words: { brass: '黄铜制的', directly: '直接地', screen: '投影幕', lamp: '放映灯' }
      },
      cet6: {
        lines: [
          'The rehearsal diagram places the glass moon beside the lamp, the brass boat in the middle and the paper bridge nearest the screen.',
          'For the premiere, the director exchanged the two outer panels without disturbing the central one. The clouds remained part of the painted backdrop.'
        ],
        options: ['铜船', '纸桥', '玻璃月', '云朵'],
        answer: [1, 0, 2],
        hint: '草图是彩排时的摆法。首演更换的是哪些位置？',
        why: '保持铜船居中，交换两端后，纸桥靠灯、玻璃月靠幕。云朵属于背景。试映时，船身上补片的影子似乎偏到了另一侧。',
        words: { diagram: '示意图', exchanged: '对调了', panels: '影板', backdrop: '舞台背景' }
      }
    },
    {
      title: '修复师的旧录音',
      task: '从抽屉里取出两张记录首演原件修复工作的卡片。',
      speaker: '档案员与退休修复师',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'Did you repair the crack in the moon and put a patch on the boat?',
          'The cracked moon was a copy. I did patch the original boat. I also stitched the original bridge.',
          'Then the curtain repair belongs in a different drawer.'
        ],
        options: ['纸桥缝补卡', '玻璃月裂纹卡', '铜船补片卡', '幕布修补卡'],
        answer: [0, 2],
        hint: '问话里有一项被修复师更正了。再听听 also 后补充的工作。',
        why: '裂开的玻璃月是复制品，首演原件的修复项目是铜船补片和纸桥缝补。拿这两张卡去比对实物。',
        words: { crack: '裂纹', patch: '补片', original: '原来的，原件的', stitched: '用针线缝补了' }
      },
      cet6: {
        lines: [
          'I have a receipt for stitching the bridge and fitting a metal rim to the moon. Shall I file both under the original production?',
          'Only the latter. We practised stitching on a replica. The invoice for patching the original boat arrived separately.',
          'I will keep the curtain receipt with the theatre records, then.'
        ],
        options: ['纸桥缝补卡', '玻璃月包边卡', '铜船补片卡', '幕布修补卡'],
        answer: [1, 2],
        hint: '辨认 the latter 指代的项目，再找出单独开票的修复工作。',
        why: '前两项中只有后者，即玻璃月包边，属于原件修复。铜船补片另有发票，纸桥缝补只是练习。两份档案都找到了。',
        words: { rim: '外缘，包边', latter: '后者', replica: '复制品', invoice: '发票' }
      }
    },
    {
      title: '白光下的破绽',
      task: '对照修复记录和现场观察，暂时撤下被调包的那块影板。',
      speaker: '修复卡与放大镜观察记录',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'Three red threads pass through the paper bridge. The boat has a silver patch on its left side.',
          'The patch is in place. The red marks are paint, with nothing on the back. The moon matches its old photograph.'
        ],
        options: ['撤下玻璃月', '撤下纸桥', '撤下铜船'],
        answer: [1],
        hint: '如果用线穿透纸张，背面应该能看到什么？',
        why: '纸桥上画了红线，背面却没有缝线。这也解释了试映时消失的针孔光点。你撤下复制品，开始追查原桥的运送记录。',
        words: { threads: '缝线', marks: '痕迹', paint: '颜料', matches: '与……相符' }
      },
      cet6: {
        lines: [
          'The printed catalogue shows a silver patch to the left of the mast. The printer later admitted that this particular photograph had been reversed.',
          'Viewed from the same side, the boat on display agrees exactly with the uncorrected image. The moon retains its documented metal rim, and the bridge bears the original maker’s signature.'
        ],
        options: ['撤下玻璃月', '撤下纸桥', '撤下铜船'],
        answer: [2],
        hint: '印刷照片左右颠倒了。与错误照片完全相符的展品有什么问题？',
        why: '原船补片应在桅杆右侧，眼前这艘却照着反印的照片把补片做在左侧。你撤下复制品，开始追查原船的运送记录。',
        words: { catalogue: '藏品图录', mast: '桅杆', reversed: '左右反转了', retains: '保留着' }
      }
    },
    {
      title: '推车去了哪里',
      task: '重走布展前原件离开展厅后的路线，按先后点选实际停靠的三站。',
      speaker: '值班员与送展员的通话',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Did you take the original straight to the classroom?',
          'No. We stopped in the repair room first. Then the photographer needed it in the darkroom. The packing room was closed.',
          'Right. The teacher signed for it in the classroom after the photos were taken.'
        ],
        options: ['暗房', '包装间', '修复室', '教室'],
        answer: [2, 0, 3],
        hint: '第一句只是提问。拍照前去过哪里，谁在拍照后签收？',
        why: '先到修复室，再进暗房拍照，最后由老师在教室签收。你在教室找到了当天的装箱清单。',
        words: { straight: '直接', photographer: '摄影师', darkroom: '暗房', signed: '签收了' }
      },
      cet6: {
        lines: [
          'According to the schedule, the photographer was supposed to receive the original before it went to the classroom. Is that accurate?',
          'The classroom was locked. We started in the packing room and proceeded directly to the darkroom. We ended the trip where the repairs had been carried out.',
          'I will amend the schedule to reflect the actual route.'
        ],
        options: ['暗房', '包装间', '修复室', '教室'],
        answer: [1, 0, 2],
        hint: '先排除临时上锁的地点。末站由那里的工作内容间接给出。',
        why: '教室未开放。送展员从包装间直达暗房，最后回到做修复工作的修复室。那里的装箱清单还在。',
        words: { schedule: '计划表', proceeded: '前往了', amend: '修订', route: '路线' }
      }
    },
    {
      title: '四季木箱',
      task: '按货架记录和尺寸筛选，标出两个可能装过原件的木箱。',
      speaker: '库房货架图与装箱清单',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'The paper bridge is forty centimetres long. It slides into a straight slot and needs a box at least that long inside.',
          'The teacher kept only copies on the top shelf. The original was on one of the other two shelves.'
        ],
        options: ['春箱 · 下层 43 厘米', '夏箱 · 上层 48 厘米', '秋箱 · 下层 39 厘米', '冬箱 · 中层 40 厘米'],
        answer: [0, 3],
        hint: 'at least 包含恰好相等的长度。再剔除只放复制品的那一层。',
        why: '夏箱所在的上层只放复制品，秋箱太短。春箱和冬箱都够长，翻出它们发运前的照片。',
        words: { slot: '狭槽，插槽', inside: '在内部', copies: '复制品', shelf: '架子的一层' }
      },
      cet6: {
        lines: [
          'The repair room reserved the middle shelf exclusively for replicas. The other two shelves held original pieces and empty containers.',
          'The boat measures thirty-eight centimetres from end to end. Protective padding occupies a further two centimetres at each end. The labels give the internal length of each box.'
        ],
        options: ['春箱 · 上层 41 厘米', '夏箱 · 上层 45 厘米', '秋箱 · 下层 42 厘米', '冬箱 · 中层 48 厘米'],
        answer: [1, 2],
        hint: '两端都要加衬垫。长度合适的箱子还得符合货架用途。',
        why: '船长 38 厘米，两端各加 2 厘米，至少需要 42 厘米。排除复制品专用的中层，只剩夏箱和秋箱。你调出两箱的发运照片。',
        words: { exclusively: '专门地', padding: '保护性衬垫', occupies: '占用', internal: '内部的' }
      }
    },
    {
      title: '寄错的箱子',
      task: '填写追查单，选出原件所在的箱子和误送的原因。',
      speaker: '发运照片背注与交接簿',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'The Winter box held the bridge with real red threads. The marks on the Spring bridge were painted. Box names are on the sides.',
          'Both lids fell off. I put the museum lid on Spring by mistake. The written addresses were correct.'
        ],
        options: ['春箱 · 箱盖装反', '冬箱 · 地址抄反', '春箱 · 地址抄反', '冬箱 · 箱盖装反'],
        answer: [3],
        hint: '箱名写在侧面，目的地标在盖子上。跟着真正的缝线找原件。',
        why: '带真缝线的原桥在冬箱内。春箱误装了博物馆的盖子，复制品才被送进展厅。你从冬箱接回纸桥。',
        words: { lids: '箱盖', mistake: '错误', addresses: '地址', written: '书面的' }
      },
      cet6: {
        lines: [
          'Only the boat photographed in the Summer box bears its patch to the right of the mast, as specified in the corrected report.',
          'The packing clerk confirmed that neither lid had been removed. While copying the dispatch sheet, she entered each destination in the column intended for the other box.'
        ],
        options: ['秋箱 · 箱盖装反', '夏箱 · 地址抄反', '夏箱 · 箱盖装反', '秋箱 · 地址抄反'],
        answer: [1],
        hint: '先用更正后的补片位置认船，再判断交接员动过箱盖还是表格。',
        why: '夏箱里的船在桅杆右侧有补片，符合更正记录。箱盖从未取下，是两栏目的地填反了。你从夏箱接回铜船。',
        words: { specified: '明确说明的', dispatch: '发运', destination: '目的地', column: '表格的栏' }
      }
    },
    {
      title: '午夜开幕',
      task: '真品已归位。按照首演当晚的顺序，依次触发三个舞台动作。',
      speaker: '老放映员与舞台助理的访谈',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'We had planned to start with the bell. What happened on opening night?',
          'We raised the moon before the boat moved. The bell rang between those two moments.',
          'And we kept the bird in its box until the next show.'
        ],
        options: ['摇铃', '放飞小鸟', '升起月亮', '开动渡船'],
        answer: [2, 0, 3],
        hint: '首演与计划有出入。铃声夹在哪两个动作之间？',
        why: '先升月，铃声响过才开船。小鸟第二场才登场。幕布亮起，观众席里传来纸张展开的沙沙声。',
        words: { planned: '原先计划', raised: '升起了', rang: '鸣响了', until: '直到' }
      },
      cet6: {
        lines: [
          'At rehearsal we rang the bell, set the boat in motion and finally raised the moon. Did the first audience see the same sequence?',
          'We retained the middle cue but swapped the other two. The bird had been cut from the programme altogether.',
          'So the boat still moved between the other two events.'
        ],
        options: ['摇铃', '放飞小鸟', '升起月亮', '开动渡船'],
        answer: [2, 3, 0],
        hint: '保留彩排的第二个动作，再交换第一和第三个动作。',
        why: '彩排时先铃、再船、后月。首演保留中间的开船动作，对调首尾，变成升月、开船、摇铃。幕前出现了一只纸兔的影子。',
        words: { sequence: '顺序', retained: '保留了', cue: '表演提示', swapped: '调换了' }
      }
    }
  ]
}
