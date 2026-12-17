import type { Adventure } from './types'

export const forest: Adventure = {
  id: 'forest',
  title: '林间寻声',
  role: '森林观察员',
  difficulty: 2,
  intro:
    '春雾里响起一串久违的鸟鸣。循着录音和林间相机的照片，替老观察员补上迁徙图鉴里空了一年的那一页。',
  ending:
    '老观察员翻开去年的素描本，画里的幼鸟叫「阿青」。你把它今春的鸣声存进图鉴，点亮南湖与山林之间的两枚图钉，领到一枚「青羽标本」纪念章。',
  stages: [
    {
      title: '雾里的第一声',
      task: '找出最早录到鸟鸣的地点，在地图上插下第一枚图钉。',
      speaker: '巡林手记与校时表',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'Three stations picked up the same bird. The pine grove shows 5:12, the wooden bridge 5:15 and the pond 5:17.',
          'The clock at the bridge runs five minutes fast. The other two clocks are accurate.'
        ],
        options: ['松树林', '木桥', '池塘'],
        answer: [1],
        hint: '快了五分钟的钟会把真实时刻显示得更晚。',
        why: '木桥显示 5:15，实际是 5:10，比松树林早两分钟。桥头录下了完整的第一声。',
        words: { stations: '观察站', grove: '小树林', accurate: '准确的' }
      },
      cet6: {
        lines: [
          'The printed log puts the first call at the wooden bridge at 5:08, followed by the pond at 5:11 and the pine grove at 5:13.',
          'When the station clock struck six, the bridge display still read 5:56. The grove was in sync with the station, as was the pond.'
        ],
        options: ['松树林', '木桥', '池塘'],
        answer: [2],
        hint: '木桥的钟在整点时还差四分钟。把这四分钟补回记录时间再比较。',
        why: '木桥的钟慢四分钟，真实时间是 5:12。池塘在 5:11 先录到了声音，水边的录音最完整。',
        words: { log: '记录表', struck: '钟敲响了', display: '显示屏', sync: '同步' }
      }
    },
    {
      title: '藏在回声里',
      task: '听记录员辨别回声，按原声出现的顺序拼出三个声音片段。',
      speaker: '记录员与录音师的通话',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'I heard a low whistle, then two quick clicks. Was that soft whistle at the end part of the song?',
          'No, that was an echo. Listen just before it. A rising note comes right after the clicks.'
        ],
        options: ['上扬音', '低哨声', '两下短响', '微弱的哨声'],
        answer: [1, 2, 0],
        hint: '末尾的微弱哨声属于回声。注意第二个人把上扬音放在哪里。',
        why: '低哨声之后是两下短响，再接一个上扬音。去掉回声，这三段就成了寻找同一只鸟的声音线索。',
        words: { whistle: '哨声', clicks: '短促的咔嗒声', echo: '回声', rising: '音调上扬的' }
      },
      cet6: {
        lines: [
          'The first thing I noticed was a rising note. I put the two sharp clicks after it and kept both whistles.',
          'The fainter whistle is a reflection. The clicks actually precede the rising note.',
          'That leaves the low whistle. I can hear it between the clicks and the rise now.'
        ],
        options: ['上扬音', '低哨声', '两下短响', '微弱的哨声'],
        answer: [2, 1, 0],
        hint: '先听清录音师对先后关系的纠正，再用最后一句定位剩余的哨声。',
        why: '两下短响在上扬音之前，低哨声夹在中间。微弱哨声来自反射，删去它后就能比对其他站点的录音了。',
        words: { fainter: '更微弱的', reflection: '反射的声音', precede: '出现在……之前' }
      }
    },
    {
      title: '树梢的连拍',
      task: '从四张照片中挑出两张，同时满足录音时段和外形特征。',
      speaker: '林间相机与观察员速写',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'The next match came from the old oak. The song started at 5:30 and stopped two minutes later. Include both the start and finish.',
          'The singer had a white stripe above its eye. The bird with a white throat stayed silent.'
        ],
        options: ['5:29 · 眼上白纹', '5:30 · 眼上白纹', '5:31 · 白喉', '5:32 · 眼上白纹'],
        answer: [1, 3],
        hint: '起止两个时刻都计入，白纹的位置也要对。',
        why: '5:30 到 5:32 包含两端。中间那张拍到的是白喉鸟，另两张眼上有白纹的照片拼出了它起飞的方向。',
        words: { match: '相符的鸣声', stripe: '条纹', throat: '喉部', silent: '不出声的' }
      },
      cet6: {
        lines: [
          'The oak camera is two minutes ahead of the sound recorder. The matching phrase runs from 5:30 through 5:32 on the recording, including both endpoints.',
          'The pale line above the eye belongs to a second bird. Our singer shows a narrow white band across the throat instead.'
        ],
        options: ['5:32 · 喉部白带', '5:33 · 眼上白纹', '5:34 · 喉部白带', '5:31 · 喉部白带'],
        answer: [0, 2],
        hint: '把录音时间换算成相机时间，再判断谁才是发声的那只鸟。',
        why: '相机快两分钟，对应的照片区间是 5:32 至 5:34。排除眼上有白纹的另一只鸟，剩下两张拍到了飞行方向。',
        words: { phrase: '一段鸣声', endpoints: '起止点', narrow: '狭窄的', band: '带状斑纹' }
      }
    },
    {
      title: '飞过林冠',
      task: '在迁徙图上依次连接三个已证实的落脚点，跳过只飞越的地方。',
      speaker: '东西两座观察塔的通话',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'It landed on the fence first. I lost sight of it as it flew over the stream. Did it stop there?',
          'No. It rested on the gate next. Then it landed on the roof of the cabin.'
        ],
        options: ['木屋屋顶', '溪边', '围栏', '大门'],
        answer: [2, 3, 0],
        hint: '飞过溪流并不代表在溪边落脚。听第二位观察员补上的两个地点。',
        why: '它先停围栏，越过小溪，在大门歇脚，最后落到屋顶。屋檐下的相机拍到了脚环。',
        words: { fence: '围栏', sight: '视野', stream: '小溪', cabin: '木屋' }
      },
      cet6: {
        lines: [
          'I have the cabin roof down as its first stop. Was the fence next, or did it land beside the stream?',
          'It passed straight over the fence. I saw it settle by the stream before it reached the roof.',
          'Then the gate must come last. My photograph there shows it leaving the roof behind.'
        ],
        options: ['木屋屋顶', '溪边', '围栏', '大门'],
        answer: [1, 0, 3],
        hint: '第一人最初的记录有误。找出第二人证实的第一站，再听最后一张照片拍在哪儿。',
        why: '溪边在屋顶之前，围栏只被飞越，最后的照片拍于大门。门柱上的相机恰好对准了它的脚环。',
        words: { passed: '经过', settle: '落下停歇', reached: '抵达', photograph: '照片' }
      }
    },
    {
      title: '脚环上的划痕',
      task: '把脚环的两张局部照片拼起来，找出档案里的完整编号。',
      speaker: '脚环特写与编号规则',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'Read the ring from the little star. The first photo shows a star, the letter F and the number four.',
          'The second photo shows that same four and a seven. A scratch after the seven looks like a one. Ignore it.'
        ],
        options: ['F447', 'F471', 'F47', 'F74'],
        answer: [2],
        hint: '两张照片里重合的数字只能读一次，划痕不属于编号。',
        why: '从星号起读到 F 和 4，第二张只补上 7。档案 F47 里夹着一段去年的录音。',
        words: { ring: '脚环', scratch: '划痕', ignore: '忽略' }
      },
      cet6: {
        lines: [
          'Each ring carries one letter followed by two digits, beginning at the star. The first picture shows F and a damaged digit that could be either four or seven.',
          'The other picture was taken in a mirror. Reading from left to right, it shows four, seven and F. Reverse that entire sequence before filing the record.'
        ],
        options: ['F44', 'F74', 'F47', 'F77'],
        answer: [1],
        hint: '第二张是镜像，字母和数字要一起反转。第一张用来核对起点。',
        why: '镜中顺序为 4、7、F，反过来就是 F74。编号和第一张的残痕相符，档案里还有一段旧录音。',
        words: { digits: '数字', damaged: '受损的', reverse: '颠倒', sequence: '排列顺序' }
      }
    },
    {
      title: '去年的空白页',
      task: '听完旧录音，选两条有证据支持的结论，补全这只鸟的迁徙记录。',
      speaker: '老观察员与档案员的录音',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'Last spring I put this ring on a young bird here in our forest. Did anyone see it again in winter?',
          'Yes. A farmer photographed the same ring at the south lake in January. We never learned which way it flew to get there.'
        ],
        options: ['去年春天在本林区戴环', '一月曾出现在南湖', '整个冬天都在南湖', '沿河道飞抵南湖'],
        answer: [0, 1],
        hint: '一次拍摄只能证明一个时间点，别把路线猜测写成观察事实。',
        why: '戴环地点和一月的照片都有记录。它在那里住了多久、怎么飞过去的还未知。今天的脚环照补上了返林这一站。',
        words: { young: '幼年的', photographed: '拍到了', winter: '冬天' }
      },
      cet6: {
        lines: [
          'The label says the young bird spent the whole winter at the south lake. What evidence did we have when we wrote that?',
          'Only a single photograph from January. The ring had been fitted here in autumn, despite the spring date on the cover.',
          'That date belongs to the sketch. We should leave the route and length of stay open.'
        ],
        options: [
          '去年春天在本林区戴环',
          '一月曾出现在南湖',
          '整个冬天都在南湖',
          '去年秋天在本林区戴环'
        ],
        answer: [1, 3],
        hint: '封面日期指向哪件作品？把标签上的推测和照片能证明的事实分开。',
        why: '春天是素描的日期，脚环在秋天戴上。唯一的照片只能证明一月到过南湖。你给旧标签加了更正，也记录了它的归来。',
        words: { evidence: '证据', fitted: '装上，戴上', despite: '尽管', sketch: '素描' }
      }
    }
  ]
}
