import type { Adventure } from './types'

export const clockwork: Adventure = {
  id: 'clockwork',
  title: '发条城的循环日',
  role: '钟楼记忆修复师',
  difficulty: 3,
  intro:
    '每晚十一点五十九分，发条城就跳回同一个清晨。全城只剩你还记得妹妹诺拉，今早，一只黄铜鸟竟用她的声音哼起了半首歌。',
  ending:
    '钟楼第一次敲满了十二下。诺拉推门进来，接上了黄铜鸟没唱完的那半首歌。街角的面包师翻过日历，给你们一人留了一个明天的面包卷。',
  stages: [
    {
      title: '颈环日记',
      task: '按鸟颈上的银环数量，抽出诺拉藏了口信的那张画。',
      speaker: '黄铜鸟保养卡与诺拉的日记',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'Every time the day repeats, the brass bird grows one more silver ring around its neck. It wears five now.',
          'I hid a message under my drawing of the bird. The day has repeated twice since I drew it.'
        ],
        options: ['两枚银环', '三枚银环', '四枚银环', '五枚银环'],
        answer: [1],
        hint: '从现在的环数往回推，注意画完以后又经历了几次循环。',
        why: '现在有五枚，画完后又添了两枚。三环那张画背面写着「让它听见桥上的清晨」。',
        words: { repeats: '重复上演', brass: '黄铜', drawing: '素描，图画' }
      },
      cet6: {
        lines: [
          'The bird acquires a silver ring whenever the day repeats, unless the morning is foggy. It currently wears five. No ring has ever been removed.',
          'Three resets have occurred since I sketched it. My message is beneath that sketch.',
          'Of those three mornings, only the middle one was clear. Fog covered the bridge on the other two.'
        ],
        options: ['两枚银环', '三枚银环', '四枚银环', '五枚银环'],
        answer: [2],
        hint: 'unless 引出不增加银环的例外。三次重置中有几次真的添了环？',
        why: '只有中间那个晴朗的清晨添了一枚环。四环素描背面写着「让它听见桥上的清晨」。',
        words: { acquires: '获得，增加', unless: '除非', sketched: '画了速写', beneath: '在……下面' }
      }
    },
    {
      title: '桥上的清晨',
      task: '按这一轮清晨的先后顺序，给黄铜鸟重放三种声音。',
      speaker: '守桥人和面包师的晨间录音',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Did the tram bell ring first again? Last time the church clock followed it, and then the ferry whistle blew.',
          'That was last time. This morning the clock came last. The tram bell rang just after the ferry whistle. Nobody played the drums.'
        ],
        options: ['电车铃', '教堂钟', '渡船汽笛', '鼓声'],
        answer: [2, 0, 1],
        hint: '第一位说的是上一次。听第二位如何描述最后一声和紧挨在一起的两声。',
        why: '这次汽笛后紧跟电车铃，教堂钟最后响。鸟喙轻轻张开，掉出一张车站寄存票。',
        words: { tram: '有轨电车', ferry: '渡船', whistle: '汽笛', followed: '紧随其后' }
      },
      cet6: {
        lines: [
          'The lamplighter insists the tram bell preceded the ferry whistle and the church clock struck last. Is that how you remember it?',
          'He is describing our previous crossing. Today the whistle was the final sound, and there were no drums.',
          'Now I remember. The echo of the church clock was still fading when the tram bell rang.'
        ],
        options: ['电车铃', '教堂钟', '渡船汽笛', '鼓声'],
        answer: [1, 0, 2],
        hint: '先排除点灯人说的那一轮。电车铃响时，哪一种声音已经在消退？',
        why: '教堂钟的回音未散，电车铃就响了，汽笛收尾。鸟喙张开，掉出一张车站寄存票。',
        words: { preceded: '先于……发生', previous: '上一次的', echo: '回声', fading: '逐渐消退' }
      }
    },
    {
      title: '会换名的柜子',
      task: '按柜门上现在的动物标记，打开诺拉用过的两只柜子。',
      speaker: '寄存票背面与站长交接簿',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'My two lockers face each other across the hall. One of them has a bent handle.',
          'The fox faces the owl. The hare faces the moth. Only the moth has a bent handle. The labels have not changed today.'
        ],
        options: ['狐狸柜', '野兔柜', '猫头鹰柜', '飞蛾柜'],
        answer: [1, 3],
        hint: '先找把手弯了的柜子，再找正对它的柜子。',
        why: '飞蛾柜的把手弯了，正对它的是野兔柜。你取出一张玻璃底片和一卷打孔纸带。',
        words: { lockers: '寄存柜', bent: '弯曲的', handle: '把手', labels: '标签' }
      },
      cet6: {
        lines: [
          'My belongings occupy two lockers directly opposite each other. One has a cracked handle.',
          'On the original plan, the fox faced the owl and the hare faced the moth.',
          'After the last reset, the keeper exchanged the owl and moth labels without moving the lockers. The only cracked handle is on the door currently marked with a fox.'
        ],
        options: ['狐狸柜', '野兔柜', '猫头鹰柜', '飞蛾柜'],
        answer: [0, 3],
        hint: '先在旧平面图上交换两张标牌，柜子和把手的位置都不动。',
        why: '狐狸柜对面原来贴着猫头鹰，换牌后变成了飞蛾。两只柜里藏着一张玻璃底片和一卷打孔纸带。',
        words: {
          belongings: '随身物品',
          opposite: '正对面的',
          cracked: '有裂纹的',
          exchanged: '调换了'
        }
      }
    },
    {
      title: '玻璃上的九点',
      task: '把放映镜拨到拍照那一分钟，按钟楼的标准时间校准。',
      speaker: '照相师与学徒的校时录音',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'The clock in the photograph says nine twenty. Should I set the viewer to that time?',
          'Wait. That is the station clock. It was five minutes fast when I took the picture. The tower clock kept the correct time.'
        ],
        options: ['09:10', '09:15', '09:20', '09:25'],
        answer: [1],
        hint: '车站的钟走快了，真实时间在表盘读数之前。',
        why: '车站钟显示九点二十，减去快的五分钟。镜面亮起，照片里你和诺拉正准备给钟楼录歌。',
        words: { photograph: '照片', viewer: '放映镜', fast: '钟表走得快的' }
      },
      cet6: {
        lines: [
          'The camera recorded a quarter past nine. I thought you said its clock was five minutes fast.',
          'I meant the platform clock. The camera clock was ten minutes behind the platform clock, which in turn was five minutes ahead of the tower.',
          'Good thing the tower kept perfect time that morning.'
        ],
        options: ['09:10', '09:15', '09:20', '09:25'],
        answer: [2],
        hint: '先从相机推到站台，再从站台推到钟楼。两个时差的方向不同。',
        why: '相机九点十五，站台比它快十分钟，钟楼比站台慢五分钟。九点二十的镜面里，你和诺拉正准备录一首二重唱。',
        words: {
          quarter: '一刻钟',
          platform: '站台',
          behind: '慢于，落后于',
          ahead: '在前，走得快'
        }
      }
    },
    {
      title: '纸带上的歌',
      task: '剔除混入的旧片段，把本轮保留的三小节依次拼回纸带。',
      speaker: '曲谱边注与剪接台记录',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'Our old song ended with Stars. This morning Nora cut that part out. She kept the other three parts.',
          'Rain comes immediately before Wheels. The song opens with Wind. Each part is played only once.'
        ],
        options: ['车轮', '星光', '风声', '雨声'],
        answer: [2, 3, 0],
        hint: '旧版的结尾已被剪掉。先找到新版开头，再接上相邻的两段。',
        why: '撤下星光，从风声起奏，雨声过后传来车轮声。纸带转过一圈，只有你的声部在唱。',
        words: { ended: '以……结束', immediately: '紧接着', wheels: '车轮', opens: '以……开场' }
      },
      cet6: {
        lines: [
          'The rehearsal score ran from Wind to Rain, then Wheels, then Stars. A pencil note proposed dropping Stars, but Nora rejected that suggestion.',
          'For the final take she omitted Rain instead. She then moved the closing passage to the beginning, preserving the relative order of the remaining two.'
        ],
        options: ['车轮', '星光', '风声', '雨声'],
        answer: [1, 2, 0],
        hint: '被否决的建议不生效。先删去正式录音中省略的段落，再移动尾段。',
        why: '删掉雨声后，把末尾的星光移到最前，风声和车轮的相对顺序不变。纸带放出你的歌声，另一个声部却是空的。',
        words: {
          rehearsal: '排练',
          rejected: '否决了',
          omitted: '省略了',
          preserving: '保留，维持'
        }
      }
    },
    {
      title: '蜡筒里有呼吸',
      task: '保留两只录有真人原声的蜡筒，排除机器复制的回声。',
      speaker: '录音室试音对话',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'Does the copying machine record every sound?',
          'It copies the notes but leaves out the breath before the first note. Both singers took a breath.',
          'I hear breathing on red and blue. The gold and white recordings start with music straight away.'
        ],
        options: ['红蜡筒', '金蜡筒', '白蜡筒', '蓝蜡筒'],
        answer: [0, 3],
        hint: '听第一声歌之前有什么声音，再对照机器会漏掉的部分。',
        why: '红、蓝两轨都保留了起唱前的呼吸。你在原声里听到了诺拉，蜡筒盒上却盖着「回声」章。',
        words: { notes: '音符', breath: '一口气，呼吸声', recordings: '录音' }
      },
      cet6: {
        lines: [
          'Our new machine reproduces breathing perfectly. What distinguishes an original from a copy now?',
          'Every copy carries a faint click at the end. The originals never do.',
          'I marked red and gold for clicks earlier. Let me correct that. The second click came from blue, not gold. White was quiet all along.'
        ],
        options: ['红蜡筒', '金蜡筒', '白蜡筒', '蓝蜡筒'],
        answer: [1, 2],
        hint: '这一轮机器会复制呼吸。听清最后改口的是哪两种颜色，再排除有咔嗒声的蜡筒。',
        why: '更正后红、蓝有咔嗒声，留下金、白两轨原声。你听见诺拉的声音，她的蜡筒盒却盖着「回声」章。',
        words: {
          reproduces: '复现，复制',
          distinguishes: '区分',
          faint: '微弱的',
          originals: '原件，原始录音'
        }
      }
    },
    {
      title: '谁抹去了诺拉',
      task: '找出把诺拉的声部误判为回声的那一步，撤销它。',
      speaker: '钟楼归档规则与当班日志',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'Midnight needs two voices. If singers share a number, the clock forgets the second singer and repeats the day.',
          'You sang first. Your number was three. Nora had number eight, but a clerk put your number on both boxes.'
        ],
        options: [
          '两盒填了相同的曲名',
          '两盒用了同一歌手编号',
          '两盒写了同一录制日期',
          '两轨起唱时间被对齐'
        ],
        answer: [1],
        hint: '看归档规则具体比较的是哪个字段。日志里哪一步让两个不同的人共用了它？',
        why: '两盒都被登记为三号。你把诺拉改回八号，钟楼重新承认了第二位歌手，黄铜鸟开始倒数。',
        words: { midnight: '午夜', share: '共用', clerk: '办事员' }
      },
      cet6: {
        lines: [
          'Under the revised policy, identical song titles, dates or singer numbers no longer trigger removal. A second voice is classified as an echo only if both tracks begin on precisely the same beat.',
          'The tower erases echoes and repeats the day until it hears two voices. Nora entered one beat late, but the editor automatically aligned both entrances before filing the duet.'
        ],
        options: [
          '两盒填了相同的曲名',
          '两盒用了同一歌手编号',
          '两盒写了同一录制日期',
          '两轨起唱时间被对齐'
        ],
        answer: [3],
        hint: '新规则只比较两个声部的起点。留意原始演唱和编辑后的差别。',
        why: '编辑器抹去了诺拉晚进的一拍。撤销自动对齐，钟楼重新识别出两位歌手，黄铜鸟开始倒数。',
        words: { revised: '修订后的', classified: '归类为', aligned: '对齐了', duet: '二重唱' }
      }
    },
    {
      title: '倒数三声',
      task: '把黄铜鸟给出的三条有效口令按执行顺序排好，启动合唱。',
      speaker: '黄铜鸟与钟楼值班员的最后通话',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Should I turn the key first, like last night?',
          'No, that made the day repeat. Open the music box first. Turn the key only after you open it. Then release the bird.',
          'So the bell will ring by itself. I can leave it alone.'
        ],
        options: ['转动钥匙', '放飞黄铜鸟', '手动敲钟', '打开八音盒'],
        answer: [3, 0, 1],
        hint: '昨晚先转钥匙的顺序已经失败。留意 first、only after 和 then。',
        why: '先打开八音盒，再转钥匙，最后放飞黄铜鸟。歌声响起，钟面露出三枚有图案的记忆盘。',
        words: { repeat: '重演', release: '放开，放飞', turn: '转动' }
      },
      cet6: {
        lines: [
          'The old manual says to release the bird after turning the key and to ring the bell by hand.',
          'Ignore that edition. The bird must be free before the lid of the music box is lifted. Only once the lid is up may you turn the key.',
          'Understood. The bell will sound on its own.'
        ],
        options: ['转动钥匙', '放飞黄铜鸟', '手动敲钟', '打开八音盒'],
        answer: [1, 3, 0],
        hint: '忽略旧版手册。注意 before 和 Only once 引出的两个先决条件。',
        why: '先让鸟飞出，再开盒，最后转钥匙。钟会自己响，歌声中慢慢浮出三枚有图案的记忆盘。',
        words: { manual: '操作手册', edition: '版本', lid: '盖子', lifted: '被抬起，打开' }
      }
    },
    {
      title: '第十二下',
      task: '把三枚记忆盘放回各自的时刻，从最早到最晚点选图案。',
      speaker: '记忆盘背面的刻字与诺拉的最后一页日记',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'Three memories can carry us into tomorrow. The bridge came first, the photograph next, and the song last.',
          'The feather goes between the key and the moon. The key does not stand for the song.',
          'At midnight, I will meet you at the door.'
        ],
        options: ['羽毛', '月亮', '钥匙'],
        answer: [2, 0, 1],
        hint: '先看羽毛在另外两枚图案之间的哪个位置，再用钥匙不代表歌声这一条排除。',
        why: '羽毛代表照片，钥匙只能代表桥，月亮对应歌声。钥匙、羽毛、月亮依次归位，时针越过了那一分钟。',
        words: { memories: '记忆', feather: '羽毛', photograph: '照片', carry: '带领' }
      },
      cet6: {
        lines: [
          'The bridge crossing preceded the photograph, which in turn came before the song. Each memory occupies one disc.',
          'Originally, the key represented the bridge, the feather the photograph and the moon the song.',
          'I exchanged the symbols on the first and last discs. Then I exchanged the symbol now on the last disc with the one in the middle. Only the symbols moved.'
        ],
        options: ['羽毛', '月亮', '钥匙'],
        answer: [1, 2, 0],
        hint: '按桥、照片、歌声列出原图案。第一轮交换结束后，末位已经换了图案，第二轮从这个新状态开始。',
        why: '原顺序为钥匙、羽毛、月亮。首尾互换得月亮、羽毛、钥匙，再换后两枚得月亮、钥匙、羽毛。时针终于向前走了。',
        words: { preceded: '先于', occupies: '占据', represented: '代表', symbols: '符号，图案' }
      }
    }
  ]
}
