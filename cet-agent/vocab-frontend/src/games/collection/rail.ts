import type { Adventure } from './types'

export const rail: Adventure = {
  id: 'rail',
  title: '雪国邮列',
  role: '夜班列车长',
  difficulty: 1,
  intro:
    '雪夜发车前，一位戴着银雪花胸针的老人托你送一封家书。雪水洇掉了地址，信封正面只剩下「给 Robin」。',
  ending:
    '湖岸的窗灯照着你的顺序闪了三下。Robin 捎来一张老照片，背面写着「邮列首任列车长与孩子」。年轻的列车长胸前，别着你在始发站见过的那枚银雪花。',
  stages: [
    {
      title: '雪夜换台',
      task: '第一遍铃响前，把装着家书的推车送到邮列出发的站台。',
      speaker: '车站电子牌与临时通知',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'The blue train at platform four carries passengers only. The mail train used to leave from platform two.',
          'Tonight the mail train leaves from the platform between those two. Bring the bags there before the first bell.'
        ],
        options: ['2 号站台', '3 号站台', '4 号站台'],
        answer: [1],
        hint: '找出旧站台和客车站台，再读临时通知里的位置关系。',
        why: '2 号是旧站台，4 号只载客。你把邮袋推到了中间的 3 号站台，铃声刚好响起。',
        words: { platform: '站台', passengers: '乘客', between: '在两者之间' }
      },
      cet6: {
        lines: [
          'The departure board still directs overnight mail to platform three. Owing to track repairs, the mail train has been moved one platform east.',
          'Platform numbers decrease as you walk east towards the lake. The only collection still taking place at the advertised platform is for newspapers.'
        ],
        options: ['2 号站台', '3 号站台', '4 号站台'],
        answer: [0],
        hint: '查清向东走时编号的变化，再核对留在原站台的是什么。',
        why: '从 3 号站台向东走一站，编号减到 2。留在 3 号的是报纸，你带着家书赶上了邮列。',
        words: { departure: '出发', repairs: '维修', decrease: '递减', advertised: '公布的' }
      }
    },
    {
      title: '三节车厢',
      task: '从车头往车尾，依次挂上今晚要用的三节车厢。',
      speaker: '调车员与列车长的对讲录音',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Should I put the empty coach right behind the engine like yesterday?',
          'Leave it at the station. Put the mail car behind the engine instead, and keep the dining car at the very back.',
          'Got it. I’ll fit the parcel car into the only space left.'
        ],
        options: ['包裹车', '餐车', '信件车', '空客车'],
        answer: [2, 0, 1],
        hint: '第二个人改了昨天的安排。先找紧挨车头和排在最后的两节。',
        why: '信件车紧跟车头，餐车收尾，中间留给包裹车。车轮转起来了，你把 Robin 的信夹进值班簿。',
        words: { coach: '客车车厢', engine: '火车头', instead: '改为', parcel: '包裹' }
      },
      cet6: {
        lines: [
          'Last night we coupled the dining car to the engine. Do you want the same arrangement for this run?',
          'The cooks complained about the noise. Put the parcel car up front, with the dining car separating it from the mail car.',
          'Understood. I’ll leave the empty coach on the siding.'
        ],
        options: ['包裹车', '餐车', '信件车', '空客车'],
        answer: [0, 1, 2],
        hint: '先排除留在侧线上的车厢，再判断餐车隔开的是哪两节。',
        why: '包裹车打头，餐车隔开它和信件车。空客车留在侧线，你带着 Robin 的信出发了。',
        words: { coupled: '挂接了', arrangement: '安排', separating: '隔开', siding: '铁路侧线' }
      }
    },
    {
      title: '雪松站分拣',
      task: '选出全部要在雪松站卸下的邮袋。',
      speaker: '分拣卡与站长补充条',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'Leave only bags with a tree at Cedar Station. A blue string sends a bag on to the lake, even if it has a tree.',
          'Please return my plain white bag here too. I left it on the train yesterday.'
        ],
        options: ['松树标 · 红绳', '松树标 · 蓝绳', '无标记白袋', '水波标 · 红绳'],
        answer: [0, 2],
        hint: '蓝绳会改变邮袋的去向。别漏掉站长昨天遗失的东西。',
        why: '红绳松树袋和站长的白袋下车。站长翻过 Robin 的信，发现背面有一枚缺角的旧邮戳。',
        words: { string: '细绳', return: '归还', plain: '素色的，无图案的' }
      },
      cet6: {
        lines: [
          'Normally, only bags bearing the tree symbol are unloaded at Cedar. Red ties mark bags that must stay aboard for the return trip.',
          'The lake office has requested one exception. Leave its red bag with the wave symbol at Cedar as well. Unmarked bags stay on the train.'
        ],
        options: ['松树标 · 红绳', '松树标 · 蓝绳', '无标记白袋', '水波标 · 红绳'],
        answer: [1, 3],
        hint: '先按松树标和红绳两条规则筛选，再加上湖站单独指定的例外。',
        why: '蓝绳松树袋照常卸下，红绳水波袋是特例。站长认出了信封背面那枚缺角的旧邮戳。',
        words: { bearing: '带有', aboard: '在车上', exception: '例外', unmarked: '无标记的' }
      }
    },
    {
      title: '缺角的邮戳',
      task: '查对旧邮戳，通知湖站把 Robin 对应的投递卡送来。',
      speaker: '雪松站长的放大镜记录与旧邮路索引',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'The postmark on the envelope looks like a thin moon. The first digit is missing, but the number ends in six.',
          'Lake Station has four delivery cards under the name Robin. Check both the picture and the number.'
        ],
        options: ['星星 · 16', '月牙 · 61', '星星 · 61', '月牙 · 16'],
        answer: [3],
        hint: '看清留下的是编号的第一位还是最后一位，再核对图案。',
        why: '月牙图案，末位是 6，只有月牙 16 号卡符合。湖站找到了卡片，派出邮车来接你。',
        words: { postmark: '邮戳', envelope: '信封', digit: '一位数字', delivery: '投递' }
      },
      cet6: {
        lines: [
          'Under a magnifying glass, the clerk makes out a five-pointed star and the number sixteen on the envelope. Four families at Lake Station have a member named Robin.',
          'A correction in the winter register warns that the two digits on every envelope were printed in reverse. The cards themselves are accurate.'
        ],
        options: ['星星 · 16', '月牙 · 61', '星星 · 61', '月牙 · 16'],
        answer: [2],
        hint: '勘误记录只涉及信封上的数字。图案和投递卡都没有印错。',
        why: '五角星不变，信封印出的 16 要倒过来读。湖站找出了星星 61 号卡，马上派邮车送来。',
        words: { clerk: '办事员', register: '登记簿', reverse: '相反的顺序', accurate: '准确的' }
      }
    },
    {
      title: '风雪中的会合',
      task: '按司机的要求，选出你到站门接取投递卡的时间和地点。',
      speaker: '湖站邮车司机的语音留言',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'I was due at Lake Station at five forty. The snow has slowed me down by twenty minutes.',
          'Please give me five more minutes to park after I arrive. Then meet me at the north gate. The south gate is closed.'
        ],
        options: ['05:55', '06:00', '06:05', '北门', '南门'],
        answer: [2, 3],
        hint: '先算车到站的时间，再给司机留出停车时间。听清哪扇门关了。',
        why: '05:40 晚了 20 分钟，司机还要停车 5 分钟。06:05 在北门，你拿到了一张贴着照片的卡片。',
        words: { due: '预计到达的', park: '停车', gate: '出入口' }
      },
      cet6: {
        lines: [
          'I was due at the lake at six. I expected a delay of fifteen minutes, but I’ve since made up ten.',
          'Please be at the gate five minutes before I arrive to wave me in. The north gate was cleared first, but it’s now reserved for buses. Use the opposite gate.'
        ],
        options: ['05:55', '06:00', '06:05', '北门', '南门'],
        answer: [1, 4],
        hint: '司机在路上追回了一段时间，约你提前到场。先清过雪的门现在给谁用？',
        why: '原定 06:00，晚 15 分钟又追回 10 分钟，提前 5 分钟等车正好是 06:00。北门留给巴士，你在南门接到了卡片。',
        words: { delay: '延误', cleared: '已清理积雪', reserved: '专门留给', opposite: '对面的' }
      }
    },
    {
      title: '照片的另一岸',
      task: '请司机把信送到 Robin 拍下照片的那栋建筑。',
      speaker: '投递卡背面的留言与湖区地图',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'I took this photo from my window. I still live here, right across the lake from the mill.',
          'The map shows the mill and the hotel together on the south bank. Only a small cottage stands on the north bank.'
        ],
        options: ['南岸旅店', '北岸小屋', '南岸磨坊'],
        answer: [1],
        hint: '找出镜头对准的建筑，再看看隔水相望的地方。',
        why: '磨坊在南岸，隔湖相望的是北岸唯一的小屋。司机送到了家书，Robin 很快打来电话。',
        words: { across: '在……对面', mill: '磨坊', bank: '湖岸', cottage: '小屋' }
      },
      cet6: {
        lines: [
          'The photograph attached to the card shows a cottage on the north bank. Robin asks for mail to be delivered to the building from which the photograph was taken, directly across the lake.',
          'The south bank has just two buildings, a hotel and a single-storey mill. Robin took the picture from an upstairs window.'
        ],
        options: ['南岸旅店', '北岸小屋', '南岸磨坊'],
        answer: [0],
        hint: '区分镜头里的建筑和拍照地点，再找出哪栋楼有楼上的窗户。',
        why: '镜头从南岸拍向北岸。磨坊只有一层，楼上的窗户属于旅店。信送到了，Robin 打来电话。',
        words: { attached: '贴在……上', delivered: '送达', upstairs: '楼上的', cottage: '小屋' }
      }
    },
    {
      title: '窗灯回信',
      task: '邮列即将返程，按 Robin 的请求依次点亮三盏窗灯。',
      speaker: 'Robin 从湖岸打来的电话',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Mum’s letter is here! She used to say good night from the train with two lights. Blue came first and green came last.',
          'Can you put a white light between them tonight? Keep the red one off. I’ll flash my lights back.'
        ],
        options: ['白灯', '绿灯', '蓝灯', '红灯'],
        answer: [2, 0, 1],
        hint: '保留原来打招呼的开头和结尾，找出今晚加在中间的颜色。',
        why: '蓝、白、绿三盏窗灯依次亮起。列车缓缓驶离湖站，对岸有了回应。',
        words: { lights: '灯光', between: '在两者之间', flash: '使灯光闪烁' }
      },
      cet6: {
        lines: [
          'Mum’s letter has finally arrived. Her train used to flash blue, white and green, in that order. I always answered from the shore in reverse.',
          'Would you send my old reply as your farewell tonight? Just replace the middle color with red. It’s her favorite.'
        ],
        options: ['白灯', '绿灯', '蓝灯', '红灯'],
        answer: [1, 3, 2],
        hint: '先还原 Robin 从岸上发出的回应，再按今晚的要求替换其中一色。',
        why: '旧回应是绿、白、蓝，把中间的白灯换成红灯。绿、红、蓝三道光映在雪地上。',
        words: { shore: '岸边', reverse: '相反的顺序', farewell: '告别', replace: '替换' }
      }
    }
  ]
}
