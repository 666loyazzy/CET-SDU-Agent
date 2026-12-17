import type { Book } from '@/composables/vocabSession'
import type { Chapters, Evidence, Investigation } from './missions'
import type { Scene } from './art'

export function investigation(book: Book, alt: boolean): Chapters<Investigation> {
  const six = book === 'cet6'
  const line = (
    name: string,
    scene: Scene,
    four: string,
    advanced: string,
    person?: Evidence['person']
  ): Evidence => ({ name, scene, text: six ? advanced : four, person })
  const mia = (scene: Scene, four: string, advanced: string) =>
    line('Mia · 小提琴手', scene, four, advanced, 'mia')
  const noah = (scene: Scene, four: string, advanced: string) =>
    line('Noah · 寄存员', scene, four, advanced, 'noah')
  const blue = !alt
  const fast = six !== alt
  const seal = alt ? 'moon' : 'star'
  const band = six !== alt ? 'green' : 'red'
  const otherBand = band === 'green' ? 'red' : 'green'
  const folder = (mark: string, color: string) =>
    (mark === 'star' ? '✦ 星星' : '☾ 月亮') + ' · ' + (color === 'red' ? '红丝带' : '绿丝带')
  const archive = alt ? 'east' : 'west'
  const code = six ? (alt ? [6, 3, 8] : [7, 4, 2]) : alt ? [4, 7, 6] : [3, 8, 5]
  const badge = six ? [code[2], code[0]] : [code[0], code[2]]
  const note = alt ? 'wave' : 'bird'
  const otherNote = alt ? 'bird' : 'wave'
  const lastMark = six ? 'blue' : 'black'
  const draftMark = six ? 'black' : 'blue'
  return [
    {
      title: '末班船快开了，帮琴手找回琴盒',
      question: '带哪只箱子上船？',
      clues: [
        blue
          ? mia(
              'dock',
              'My violin is in one of these cases. I attached a blue label to the handle. I need the music in the side pocket for tonight’s finale. Can you help?',
              'The cases look nearly identical. To distinguish mine, I attached a label to the handle. The flutist chose red, whereas mine is blue. The only handwritten copy of our finale should be inside.'
            )
          : mia(
              'dock',
              'A red label is tied to the handle of my violin case. I need the music inside it for tonight’s finale. Will you help me find it?',
              'Ignore the blue label on the flute case. Mine bears a red one, although the cable case may have an identical label. The only handwritten copy of our finale should be inside.'
            ),
        noah(
          'depot',
          'Each instrument case has a silver lock. The one with the brass lock is full of cables. I put all three on the same shelf.',
          'With the exception of the cable case, which has a brass lock, every case here has a silver one. I put them all on the same shelf as soon as the rehearsal ended.'
        ),
        line(
          '寄存单 · 17 号',
          'depot',
          'Storage receipt. Violin, silver lock. The rain has washed away the color of the label. One side pocket was open when we received the case.',
          'The claim receipt lists two instruments. Both have silver locks. The only entry marked “brass” is for cables. One side pocket on the violin case was already open on arrival.'
        )
      ],
      puzzle: { kind: 'cases', blue },
      hint: '把 Mia 提到的标签颜色和寄存员说的乐器锁扣对照起来。',
      outcome: '琴盒找到了，侧袋里却只剩一张咖啡店小票。Mia 手写的终曲乐谱去哪儿了？'
    },
    {
      title: '侧袋里的小票',
      question: '按真实时间，依次点选 Mia 去过的地方。',
      clues: [
        mia(
          'boat',
          'I remember leaving the rehearsal room at eight ten. Noah took my case at eight twenty. I was at the café for just a minute, but the receipt looks wrong.',
          'When I left the rehearsal room, the harbor clock showed eight ten. Noah logged my case exactly ten minutes later. The time on this café receipt doesn’t seem to fit either event.'
        ),
        line(
          '雨渍小票',
          'cafe',
          fast
            ? 'Harbor Café. Hot tea. Printed at 8:25 p.m. Ask the cashier about the clock on the register.'
            : 'Harbor Café. Hot tea. Printed at 8:05 p.m. Ask the cashier about the clock on the register.',
          fast
            ? 'Harbor Café. Transaction recorded at 8:25 p.m. This receipt was printed immediately upon payment. The register has yet to be reset.'
            : 'Harbor Café. Transaction recorded at 8:05 p.m. This receipt was printed immediately upon payment. The register has yet to be reset.'
        ),
        line(
          '收银员的便签',
          'cafe',
          fast
            ? 'Our register is ten minutes fast. The harbor clock is accurate. Please use the harbor clock.'
            : 'Our register is ten minutes slow. The harbor clock is accurate. Please use the harbor clock.',
          fast
            ? 'At eight sharp by the harbor clock, our register already read eight ten. The discrepancy has remained constant all evening.'
            : 'At eight sharp by the harbor clock, our register still read seven fifty. The discrepancy has remained constant all evening.'
        )
      ],
      puzzle: { kind: 'order', options: ['寄存处', '排练室', '咖啡店'], answer: [1, 2, 0] },
      hint: '先校正小票时间，再把它放进离开排练室和寄存琴盒的时间线。',
      outcome: '20:15，Mia 在咖啡店停留。收银员记起来了，一阵风把几页乐谱吹到了柜台下。'
    },
    {
      title: '三份防雨封套',
      question: '点选与终曲对应的封套，核对丝带和封印。',
      clues: [
        line(
          '收银员的证词',
          'cafe',
          'A gust blew the pages under my counter. I put them in a folder and tied it with a ' +
            band +
            ' ribbon. The other music had a ' +
            otherBand +
            ' ribbon. A volunteer collected both.',
          'When the gust scattered the pages, I rescued two sets of music. The choir’s folder was tied with a ' +
            otherBand +
            ' ribbon. I used the only other color we had for the loose sheets that fell from the violin case.'
        ),
        mia(
          'boat',
          'I draw a tiny ' +
            seal +
            ' on every page of the finale. The volunteers copy that mark onto the seal of the folder. They do the same for the choir.',
          'The volunteers reproduce the emblem on each score when they seal a folder. My finale carries a ' +
            seal +
            ', as does the choir’s score. Someone may have used the same color ribbon for the posters.'
        ),
        line(
          '封套清单',
          'cafe',
          'Green and red ribbons only. One folder holds posters. Nobody has opened a folder since the volunteer left the café.',
          'The only available ribbons were green and red. The third folder contains posters, which were sealed without consulting the musicians.'
        )
      ],
      puzzle: {
        kind: 'select',
        options: [folder(seal, band), folder(seal, otherBand), folder(alt ? 'star' : 'moon', band)],
        answer: 0
      },
      hint: '先从证词中推断丝带颜色，再看 Mia 在每页乐谱上画了什么。',
      outcome: '封套编号确认了。交接单上有一枚盖歪的海鸥章，送件人是志愿者 Leo。'
    },
    {
      title: '海鸥章指向哪里？',
      question: '沿码头路标选一处收件点，找 Leo 留下的封套。',
      clues: [
        line(
          'Leo 的留言',
          'cafe',
          'I had to catch an earlier ferry. I left your folder in the archive next to the clock tower. There are two archives, one on each side. Check the stamp on the delivery slip.',
          'My usual destination would have been the ticket office, but the clerk had left. I deposited the folder at one of the two archives on either side of the clock tower. The stamp tells you which one.'
        ),
        line(
          '交接单背面',
          'dock',
          'A gull stands on a stamp shaped like a ' +
            (archive === 'west' ? 'triangle' : 'circle') +
            '. The ink is still wet. There is no street name.',
          'The printed address has been crossed out. Beneath it, a gull appears inside a ' +
            (archive === 'west' ? 'triangle' : 'circle') +
            '. Only the shape around the gull identifies the destination.'
        ),
        line(
          '钟楼路标',
          'tower',
          'The west archive uses a triangle. The east archive uses a circle. The ticket office uses a square.',
          'The archive facing the sunset uses a triangular stamp. Its counterpart facing the sunrise uses a circular one. Only the ticket office uses a square.'
        )
      ],
      puzzle: {
        kind: 'select',
        options: ['西侧档案室', '钟楼售票处', '东侧档案室'],
        answer: alt ? 2 : 0
      },
      hint: '找到海鸥外面的形状，再用钟楼路标判断方向。太阳在西边落下。',
      outcome:
        (alt ? '东' : '西') +
        '侧档案室找到了交接记录。封套已存入柜子，取件人需要凭工作牌和寄存号开柜。'
    },
    {
      title: '档案室的三位取件码',
      question: '拨动三个数字，打开装有封套的储物柜。',
      clues: [
        line(
          '取件说明',
          'archive',
          'Use the two digits on the volunteer’s badge in the same order. Put the last digit of the storage receipt between them. Ignore the number on the shelf.',
          'Reverse the two digits on the courier’s badge. Insert the final digit of the storage receipt between them. The number painted on the shelf is for staff use only.'
        ),
        line(
          'Leo 的工作牌',
          'archive',
          'Festival volunteer. Leo. Badge number ' + badge.join('') + '. Used for deliveries only.',
          'Courier identification. Leo, badge number ' +
            badge.join('') +
            '. The number on this badge is valid for all archive deliveries.'
        ),
        line(
          '柜门上的标签',
          'locker',
          'Shelf 91. Storage receipt 12' + code[1] + '. Return the key to the archive after use.',
          'Shelf reference 91. The folder is held under storage receipt 12' +
            code[1] +
            '. The original receipt remains with the courier.'
        )
      ],
      puzzle: { kind: 'code', answer: code },
      hint: six
        ? '工作牌两位数字先倒序，再把寄存号的末位插在中间。'
        : '看工作牌的两个数字，寄存号末位填在它们中间。',
      outcome: '柜门弹开，封套里竟有三版结尾。Mia 的船快开了，只能带走一个版本。'
    },
    {
      title: '最后八小节',
      question: '把正确的终稿交给 Mia。',
      clues: [
        mia(
          'locker',
          'I signed the final score in ' +
            lastMark +
            ' ink. My first draft has the same signature, so look for a little ' +
            note +
            ' in the margin of the last page as well.',
          'I signed both the draft and the final revision in ' +
            lastMark +
            ' ink. The printer’s copy bears a ' +
            draftMark +
            ' signature. Only the revision has a ' +
            note +
            ' in the margin as well as my original signature.'
        ),
        line(
          '排练笔记',
          'archive',
          'A ' +
            otherNote +
            ' in the margin means the older ending. The printer signed a spare copy in ' +
            draftMark +
            ' ink. Mia will play only the new ending.',
          'The ending marked with a ' +
            otherNote +
            ' was abandoned after rehearsal. Although the printer reproduced the correct sketch on a spare copy, the color of the signature gives it away.'
        )
      ],
      puzzle: {
        kind: 'select',
        options: [
          lastMark + ' · ' + otherNote,
          draftMark + ' · ' + note,
          lastMark + ' · ' + note
        ].map((s) =>
          s
            .replace('black', '黑色签名')
            .replace('blue', '蓝色签名')
            .replace('wave', '波浪')
            .replace('bird', '小鸟')
        ),
        answer: 2
      },
      hint: '要同时满足签名墨水的颜色和最后一页页边的图案。',
      outcome: 'Mia 收好终稿，在登船口拉出了失而复得的八小节。档案室的工作人员也跟着哼了起来。'
    }
  ]
}
