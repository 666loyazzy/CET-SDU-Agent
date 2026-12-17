import type { Adventure } from './types'

export const inn: Adventure = {
  id: 'inn',
  title: '云上旅舍',
  role: '浮空旅店管家',
  difficulty: 1,
  intro:
    '云上旅舍每住进一位客人，前台就会自动折出一只叫早纸鸟。今夜只有霞光画师艾拉进门，桌上却站着两只。找出第二位房客，赶在日出前送他们乘热气球启程。',
  ending:
    '热气球升过云顶，千家万户的窗帘同时鼓了起来。两只纸鸟捎回艾拉画的明信片。你翻到背面，闻见了零号房的早餐。那是晨风留给你的签名。',
  stages: [
    {
      title: '会唱歌的镜子',
      task: '把一把合适的房门钥匙交给艾拉。',
      speaker: '艾拉的入住单与客房名册',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'I need a west window to paint the sunset. My colors fade if a mirror sings near them.',
          'Pine and Shell face west. Star and Feather face east. Only the mirrors in Shell and Feather sing.'
        ],
        options: ['贝壳房', '羽毛房', '松树房', '星星房'],
        answer: [2],
        hint: '先找能看日落的两间房，再排除镜子会唱歌的那间。',
        why: '松树房和贝壳房朝西，只有松树房的镜子安静。你刚递出钥匙，第二只纸鸟就钻进了艾拉的雨伞。',
        words: { sunset: '日落', fade: '褪色', mirror: '镜子', face: '朝向' }
      },
      cet6: {
        lines: [
          'My reservation specifies a western view. Since my commission has changed from sunset to sunrise, I now need an eastern window. Even a single note from a mirror will ruin my colors.',
          'Only Star and Feather face east. The only singing mirror in that pair used to hang in Feather. The two rooms exchanged mirrors at noon.'
        ],
        options: ['贝壳房', '羽毛房', '松树房', '星星房'],
        answer: [1],
        hint: '画作委托变了，镜子也换过位置。分两步更新客房名册。',
        why: '艾拉改画日出，要选东向房。两间房在中午交换了镜子，现在星星房会唱歌，羽毛房很安静。第二只纸鸟钻进了艾拉的雨伞。',
        words: { reservation: '预订', commission: '委托创作的画作', note: '音符', exchanged: '互换了' }
      }
    },
    {
      title: '伞里的小客人',
      task: '听完伞边的对话，把小客人还需要的两件东西放进升降篮。',
      speaker: '艾拉与伞里的声音',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'You’re shaking under my umbrella! Shall I send up a wool scarf, some hot tea and a lantern?',
          'The scarf would be lovely. Your lantern is bright enough. Could I have an empty cup instead of the tea? I sleep in one.'
        ],
        options: ['羊毛围巾', '热茶', '提灯', '空杯子'],
        answer: [0, 3],
        hint: '留意小客人要拿什么当床，以及哪件东西已经够用了。',
        why: '小客人要围巾保暖，想睡在空杯子里。伞下已有灯，也不用送茶。篮子落地时，一张零号房的早餐券从伞缝里飘了出来。',
        words: { shaking: '发抖', wool: '羊毛', lantern: '提灯', empty: '空的' }
      },
      cet6: {
        lines: [
          'Your note asked for an empty cup and a wool scarf. Shall I add a pot of tea and a lantern?',
          'I found a cup under the umbrella, and wool makes me sneeze. Do send the lantern. I’d appreciate the tea as well, just for the scent of the rising steam.'
        ],
        options: ['羊毛围巾', '热茶', '提灯', '空杯子'],
        answer: [1, 2],
        hint: '原订单里的两件东西后来还需要吗？留意第二位说话人强调的请求。',
        why: '杯子已经找到了，羊毛又会让小客人打喷嚏。它要一盏灯，还想闻热茶的香气。篮子落地时，一张零号房的早餐券飘了出来。',
        words: { sneeze: '打喷嚏', appreciate: '感激，乐意接受', scent: '香气', steam: '蒸汽' }
      }
    },
    {
      title: '零号房的早餐',
      task: '按上餐顺序打开三只香气瓶，让香味飘进零号房。',
      speaker: '早餐券与厨房配方',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'Guests in Room Zero eat only smells. Please serve three scents, one at a time. Keep the pine bottle closed or trees will grow through the roof.',
          'The smell of toast must arrive before orange but after mint.'
        ],
        options: ['橙香', '薄荷香', '烤面包香', '松木香'],
        answer: [1, 2, 0],
        hint: '用烤面包香做参照。哪种香味比它早，哪种比它晚？',
        why: '烤面包香在薄荷之后、橙香之前。第三缕香气飘进屋，纸鸟衔出一张小小的登乘牌，牌上的图案沾满了颜料。',
        words: { serve: '端上，供应', scents: '香气', toast: '烤面包', mint: '薄荷' }
      },
      cet6: {
        lines: [
          'Room Zero takes its breakfast in the form of three scents. Yesterday, mint came first, followed by toast and finally orange.',
          'The guest requests the reverse of yesterday’s sequence, with one adjustment. Please substitute pine for the scent that opened yesterday’s meal.'
        ],
        options: ['橙香', '薄荷香', '烤面包香', '松木香'],
        answer: [0, 2, 3],
        hint: '先把昨天的顺序倒过来。替换的对象是昨天最先上桌的香味。',
        why: '昨天是薄荷、烤面包、橙香。倒序后用松木香替换薄荷，得到橙香、烤面包香、松木香。纸鸟衔出一张沾满颜料的登乘牌。',
        words: { reverse: '相反的顺序', sequence: '次序', adjustment: '调整', substitute: '用……代替' }
      }
    },
    {
      title: '空白的第二行',
      task: '根据登乘牌的底色和印记，在旅客簿第二行补上小客人的身份。',
      speaker: '艾拉与屋顶检票员',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'I see a shell on the ticket. The paper looks gold. How do I read it?',
          'Gold means evening wind and silver means morning wind. A shell stands for the bay. A leaf means the valley.',
          'Oh, the gold was paint! The paper is silver.'
        ],
        options: ['山谷晨风', '海湾晚风', '山谷晚风', '海湾晨风'],
        answer: [3],
        hint: '听到最后再确定底色。印记和底色各说明一件事。',
        why: '擦掉金色颜料，银底代表晨风，贝壳代表海湾。你写下“海湾晨风”，伞里的小客人打了个哈欠，整排窗帘都飘了起来。',
        words: { shell: '贝壳', silver: '银色的', bay: '海湾', valley: '山谷' }
      },
      cet6: {
        lines: [
          'Once I rubbed off the paint, I thought I saw a shell on a silver ticket. That would be a morning wind bound for the bay, wouldn’t it?',
          'Exactly. Gold indicates an evening wind, and a leaf directs the bearer to the valley.',
          'Wait, the shell was on my glove. The silver ticket actually bears a leaf.'
        ],
        options: ['山谷晨风', '海湾晚风', '山谷晚风', '海湾晨风'],
        answer: [0],
        hint: '检票员认可的是解读规则。艾拉最后更正了哪件物品上的图案？',
        why: '贝壳印在手套上。银色登乘牌的叶片指向山谷，银底对应晨风。你写下“山谷晨风”，伞里的小客人打了个哈欠，整排窗帘都飘了起来。',
        words: { bound: '前往……的', indicates: '表明', bearer: '持票人', bears: '带有，印有' }
      }
    },
    {
      title: '屋顶放飞仪式',
      task: '依次执行三个动作，让艾拉和晨风乘上第一班热气球。',
      speaker: '登乘名单与屋顶值班手册',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'The painter and the morning wind are flying to the bay together. Pull the blue ribbon for the bay or the gold one for the valley.',
          'On morning flights, send both paper birds first. Give the ribbon signal next, then release the balloon.'
        ],
        options: ['拉金丝带', '放飞热气球', '放出两只纸鸟', '拉蓝丝带'],
        answer: [2, 3, 1],
        hint: '先看目的地对应哪条丝带，再找出丝带信号前后的动作。',
        why: '海湾航线用蓝丝带。两只纸鸟先探路，蓝丝带一响，你放飞了热气球。',
        words: { ribbon: '丝带', flights: '航班', signal: '信号', release: '放飞' }
      },
      cet6: {
        lines: [
          'The boarding list pairs the painter with the morning wind on the valley route. Blue signals a bay crossing, while gold signals a valley flight.',
          'The printed manual says to send both paper birds ahead of the ribbon signal and release the balloon last.',
          'An amended notice reverses the first two steps whenever a morning wind is aboard.'
        ],
        options: ['拉金丝带', '放飞热气球', '放出两只纸鸟', '拉蓝丝带'],
        answer: [0, 2, 1],
        hint: '山谷航线和海湾航线颜色不同。再看修订通知对晨风乘客的特别规定。',
        why: '山谷航线用金丝带。晨风登乘时，手册前两步要互换。你先拉金丝带，再放出纸鸟，最后放飞热气球。',
        words: { route: '航线', manual: '手册', amended: '修订过的', aboard: '在气球上' }
      }
    }
  ]
}
