import four from './ferry-cet4.mp3'
import six from './ferry-cet6.mp3'
import pier4 from './broadcasts/cet4-pier.m4a'
import pass4 from './broadcasts/cet4-pass.m4a'
import route4 from './broadcasts/cet4-route.m4a'
import frequency4 from './broadcasts/cet4-frequency.m4a'
import cues4 from './broadcasts/cet4-cues.m4a'
import pier6 from './broadcasts/cet6-pier.m4a'
import pass6 from './broadcasts/cet6-pass.m4a'
import route6 from './broadcasts/cet6-route.m4a'
import frequency6 from './broadcasts/cet6-frequency.m4a'
import cues6 from './broadcasts/cet6-cues.m4a'
import type { Book } from '@/composables/vocabSession'
import type { Chapters, Transmission } from './missions'

const audio = {
  cet4: {
    pier: {
      recording: pier4,
      lines: [
        'This is harbor control. The sign at the ticket office still says Pier Two, but a fishing boat is using that space tonight. If you are playing in the festival, take your instrument to Pier Four. All other passengers should wait at Pier Three. Our volunteers will collect the empty cases at Pier One.'
      ]
    },
    pass: {
      recording: pass4,
      lines: [
        'I found two festival passes next to the stairs. One has a green ribbon and the other is yellow. Which one belongs to the violin player?',
        "The yellow one is mine. She's wearing a green ribbon in her photo. Can you leave hers at the information desk?",
        "Sure. I'll bring yours to the café when my shift ends. You can meet me there."
      ]
    },
    route: {
      recording: route4,
      lines: [
        'Welcome to the island. The festival bus is waiting outside. The last stop is the concert hall. Before that, we will call at the lighthouse. Our first stop is the old market. After the show, the bus will follow the same route in reverse. The museum is closed for repairs, so we will skip it in both directions.'
      ]
    },
    frequency: {
      recording: frequency4,
      lines: [
        "You've reached the festival sound team. We used channel six during rehearsal, but there's too much noise on that channel now. The musicians on the main stage should switch to channel eight. For the small stage in the garden, please stay on channel three. Keep channel five clear for the camera crew."
      ]
    },
    cues: {
      recording: cues4,
      lines: [
        'Are we opening with the drums, like we did yesterday?',
        "We've changed the plan. Start with a recording of the waves. As the sound fades, bring up the blue lights. Wait for Mia to raise her bow, then ring the bell.",
        'And after the last song?',
        'Ring the bell first. Then play the waves again. Leave the blue lights until the very end.'
      ]
    }
  },
  cet6: {
    pier: {
      recording: pier6,
      lines: [
        'A revised boarding notice for passengers bound for the festival. Despite the number printed on your ticket, Pier Four is now reserved exclusively for unloading equipment. The audience should assemble at Pier Five. Performers were originally directed to Pier Three. However, to avoid congestion, they are to board at the pier immediately to the west of it. Pier numbers increase from west to east.'
      ]
    },
    pass: {
      recording: pass6,
      lines: [
        'Two passes were handed in on the upper deck. I assume the violinist is looking for the one with the silver ribbon.',
        'Actually, that belongs to the photographer. Our soloist exchanged her silver ribbon for a purple one after the rehearsal. Has either pass been collected?',
        'Neither. I was about to leave both at reception.',
        'The photographer can pick his up there, but do me a favor and deliver the other one to the café. Our soloist is waiting there.'
      ]
    },
    route: {
      recording: route6,
      lines: [
        'An update on the island shuttle service. Contrary to the route illustrated in your festival guide, the vehicle will bypass the old market altogether. The museum remains the last stop before the concert hall, where the service terminates. We will pause at the lighthouse before reaching the museum. For those leaving after the performance, the return service will retrace the outward journey in reverse, with no additional stops.'
      ]
    },
    frequency: {
      recording: frequency6,
      lines: [
        "Sound engineers, please disregard the frequency chart distributed at this afternoon's rehearsal. The garden stage has been allocated channel seven, previously assigned to the main stage. The main stage was supposed to move to channel nine. Since the camera crew is still using it, however, the musicians there should tune to the channel immediately below nine. Channel three remains available for announcements only."
      ]
    },
    cues: {
      recording: cues6,
      lines: [
        "The director's notes are rather ambiguous. Does the bell still signal the beginning of the show?",
        'Only at the end of the evening. For the opening, the blue lights must be on before we play the recording of the waves. The bell should follow as soon as the recording fades.',
        'Shall I simply reverse those cues for the closing sequence?',
        'Almost. Start with the bell, as you suggested, but switch on the blue lights before you bring back the sound of the sea.'
      ]
    }
  }
}

export function broadcasts(book: Book, alt: boolean): Chapters<Transmission> {
  const advanced = book === 'cet6'
  const clips = audio[book]
  const gate = advanced ? 5 : 10
  const objective = alt ? '离港' : '关闸'
  const shuttle = advanced ? [2, 1, 3] : [0, 2, 3]
  const opening = advanced ? [1, 0, 2] : [0, 1, 2]
  const closing = advanced ? [2, 1, 0] : [2, 0, 1]
  return [
    {
      title: '末班渡轮的临时通知',
      scene: 'radio',
      question: '原定 21:00 离港，设置最新的' + objective + '时间。',
      recording: advanced ? six : four,
      lines: [
        advanced
          ? 'A correction to our earlier announcement. The delay to the nine o’clock ferry has been reduced from twenty minutes to ten. The boarding gate will close five minutes prior to departure.'
          : 'Attention, festival guests. The nine o’clock ferry will leave fifteen minutes late. Boarding closes five minutes before the new departure time.'
      ],
      puzzle: { kind: 'clock', answer: gate + (alt ? 5 : 0) },
      hint:
        (advanced ? '留意 reduced from 和 to 后面各自的数字。' : '先听清延误时长。') +
        (alt ? '这次要记录开船的时刻。' : '关闸比离港早五分钟。'),
      outcome:
        (advanced
          ? '延误由 20 分钟缩短至 10 分钟，21:05 关闸，21:10 开船。'
          : '渡轮晚开 15 分钟，21:10 关闸，21:15 开船。') + '码头的指示牌却还没来得及更新。'
    },
    {
      title: '消失的登船队伍',
      scene: 'boat',
      ...clips.pier,
      question: alt
        ? '观众举着旧船票来问路，带他们去几号码头？'
        : 'Mia 带着小提琴赶到，该把她送到几号码头？',
      puzzle: {
        kind: 'select',
        options: ['2 号码头', '3 号码头', '4 号码头', '5 号码头'],
        answer: advanced ? (alt ? 3 : 0) : alt ? 1 : 2
      },
      hint: alt
        ? '听 audience 或 other passengers 对应的地点。'
        : advanced
          ? '乐手改去 3 号码头正西边的相邻码头，编号向东递增。'
          : '注意 playing in the festival 对应的码头。',
      outcome:
        (advanced
          ? '乐手从 3 号向西移一处，到 2 号码头。观众在 5 号集合。'
          : '演出人员在 4 号码头，普通乘客在 3 号码头。') + '渡轮终于驶离港口。'
    },
    {
      title: '甲板上的两张通行证',
      scene: 'sea',
      ...clips.pass,
      question:
        '选出' + (alt ? (advanced ? '摄影师' : '男乘客') : '小提琴手') + '的通行证丝带和领取地点。',
      puzzle: {
        kind: 'pass',
        ribbons: advanced ? ['银色', '紫色', '绿色'] : ['黄色', '绿色', '蓝色'],
        desks: [advanced ? '接待处' : '问讯台', '咖啡店', '楼梯口'],
        answer: [alt ? 0 : 1, Number(advanced !== alt)]
      },
      hint: '两个人的通行证要分开送。注意对话里的 hers、mine 或 the other one 分别指谁。',
      outcome:
        (advanced
          ? '独奏者换了紫丝带，要去咖啡店领取。银色的留在接待处给摄影师。'
          : '绿色的留在问讯台给琴手，黄色的送去咖啡店给男乘客。') + '两张证件都有人认领了。'
    },
    {
      title: '雾中的接驳车',
      scene: 'shuttle',
      ...clips.route,
      question: alt
        ? '排出散场返程的三个地点，从音乐厅出发。'
        : '按去程先后点选实际停靠的三站，跳过不停的站。',
      puzzle: {
        kind: 'order',
        options: ['旧市场', '博物馆', '灯塔', '音乐厅'],
        answer: alt ? [...shuttle].reverse() : shuttle
      },
      hint:
        (advanced
          ? 'bypass 表示跳过某站，terminates 指线路终点。'
          : '注意临时关闭的站点和 first stop。') + (alt ? '返程要倒序。' : ''),
      outcome:
        (advanced
          ? '去程依次经过灯塔、博物馆、音乐厅，跳过旧市场。'
          : '去程依次经过旧市场、灯塔、音乐厅，跳过博物馆。') + '返程方向相反。'
    },
    {
      title: '耳机里的杂音',
      scene: 'radio',
      ...clips.frequency,
      question: '为' + (alt ? '花园小舞台' : '主舞台') + '调好最新的对讲频道。',
      puzzle: { kind: 'channel', answer: alt ? (advanced ? 7 : 3) : 8 },
      hint: alt
        ? '留意 garden stage 对应的频道。'
        : advanced
          ? '9 频道仍由摄像组占用，听清 immediately below。'
          : '排练用的旧频道有杂音。留意 switch to 后面的数字。',
      outcome:
        (advanced
          ? '主舞台改用比 9 低一档的 8 频道，花园舞台分到 7 频道。'
          : '主舞台从 6 频道切到 8 频道，花园舞台留在 3 频道。') + '导演的声音清晰了。'
    },
    {
      title: '导演的最后一条口令',
      scene: 'stage',
      ...clips.cues,
      question: '按导演最新的安排，依次点亮' + (alt ? '谢幕' : '开场') + '的三个提示。',
      puzzle: {
        kind: 'order',
        options: ['海浪声', '蓝灯', '钟声', '鼓声'],
        answer: alt ? closing : opening
      },
      hint: alt
        ? '等两位说话人确认 closing 或 after the last song 后的次序。'
        : '听清开头的安排和后面的更正，别把散场安排混进来。',
      outcome:
        (alt
          ? advanced
            ? '谢幕先响钟，再亮蓝灯，最后播放海浪声。'
            : '谢幕先响钟，接着放海浪声，最后亮蓝灯。'
          : advanced
            ? '开场先亮蓝灯，再放海浪声，海浪声淡出后敲钟。'
            : '开场先放海浪声，再亮蓝灯，等 Mia 举弓才响钟。') + '导演在耳机里说了一声 “Perfect.”'
    }
  ]
}
