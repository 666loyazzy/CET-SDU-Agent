import type { Adventure } from './types'

export const orchard: Adventure = {
  id: 'orchard',
  title: '落日果篮铺',
  role: '果园集市配篮员',
  difficulty: 1,
  intro: '一阵风吹散了五张订单，最后一张还缺了署名。赶在日落巡游前备齐五份货，找出那位神秘客人。',
  ending: '你把第五篮送到台前，乐手们把空果箱翻过来当鼓。果园灯串亮起，巡游的第一首歌送给你。',
  stages: [
    {
      title: '茶馆的第一单',
      task: '从货架上选出两筐符合茶馆要求的水果。',
      speaker: '茶馆手写单与采摘牌',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'Choose two kinds of fruit for our tea. We want a sharp taste, but nothing picked before Friday.',
          'The pears, plums and apples are sour. We picked them on Thursday, Friday and Saturday in that order. The peaches are sweet.'
        ],
        options: ['梨', '李子', '苹果', '桃子'],
        answer: [1, 2],
        hint: 'sharp 在口味里指酸爽。再看哪一天开始符合采摘要求。',
        why: '周五的李子和周六的苹果都偏酸。茶馆刚收下两筐，校车就停在了摊位前。',
        words: {
          sharp: '味道酸爽的',
          picked: '采摘的',
          sour: '酸的'
        }
      },
      cet6: {
        lines: [
          'The tearoom normally takes the sweetest fruit. For this particular batch, however, it wants two varieties with a tart finish, both harvested after the showers ended on Friday morning.',
          'The pears, plums and apples are all tart. We picked them on Friday afternoon, Thursday and Saturday respectively. Only the peaches are sweet.'
        ],
        options: ['梨', '李子', '苹果', '桃子'],
        answer: [0, 2],
        hint: '以这批茶的特别要求为准。时间界线是周五上午雨停时。',
        why: '桃子偏甜，李子周四就已采下。雨后采收的梨和苹果入篮，校车也到了。',
        words: {
          varieties: '品种',
          tart: '带酸味的',
          harvested: '采收的',
          respectively: '依次，分别'
        }
      }
    },
    {
      title: '校车捎话',
      task: '按最新人数选一篮苹果，刚好够分给所有要领的人。',
      speaker: '集市助手与带队老师',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'Shall I bring the basket for twelve children? The plan was to give each child two apples.',
          'Two children have gone home. Our two teachers would like one apple each, though. Nobody else needs one.'
        ],
        options: ['20 个苹果', '22 个苹果', '24 个苹果', '26 个苹果'],
        answer: [1],
        hint: '孩子和老师每人领的数量不同，先扣掉已经回家的孩子。',
        why: '十名孩子各分两个，两名老师各分一个，共 22 个。你把篮子交给校车上的老师，篮底还压着一张河岸地图。',
        words: {
          basket: '篮子',
          each: '每人，每个',
          though: '不过'
        }
      },
      cet6: {
        lines: [
          'I have put aside two apples for each of the twelve children, plus one for each of the two teachers. Does that still stand?',
          'Only one child is absent. The teachers have brought their own fruit, but please include one apple apiece for the driver and the guide.'
        ],
        options: ['20 个苹果', '22 个苹果', '24 个苹果', '26 个苹果'],
        answer: [2],
        hint: '先确定孩子人数，分清自带水果的人和临时加餐的人。',
        why: '十一名孩子需要 22 个，老师自备，司机和导游各一个，共 24 个。老师从篮底发现一张河岸地图。',
        words: {
          aside: '在一旁，put aside 表示预留',
          absent: '缺席的',
          include: '把……算进去',
          apiece: '每人各一份'
        }
      }
    },
    {
      title: '河岸野餐会',
      task: '选出两份能按时食用、包装也能在河岸退还的水果。',
      speaker: '河岸地图上的留言与包装记录',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'We leave tonight for a picnic tomorrow. Pick two packs marked “ready tomorrow”. Only wooden boxes can be returned at the river stall.',
          'Grapes, figs and cherries are marked “ready tomorrow”. The peaches are for today. Only the cherries come in glass jars.'
        ],
        options: ['木盒桃子', '玻璃罐樱桃', '木盒葡萄', '木盒无花果'],
        answer: [2, 3],
        hint: '先看哪些水果标着明日食用，再检查河岸摊位能收回哪种容器。',
        why: '木盒葡萄和无花果都标着明天食用，盒子也能归还。野餐队来取货时，捎来了面包师的语音留言。',
        words: {
          marked: '标明的',
          wooden: '木制的',
          jars: '玻璃罐',
          figs: '无花果'
        }
      },
      cet6: {
        lines: [
          'The picnic has been brought forward by a day, so please disregard our request for fruit that ripens tomorrow. We need two portions to serve this afternoon. Every container must be returnable at the river stall.',
          'Only the figs need another day. The peaches, cherries and grapes are ripe. The stall accepts wooden boxes and glass jars, except for the tall jars used for grapes.'
        ],
        options: ['木盒桃子', '矮玻璃罐樱桃', '高玻璃罐葡萄', '木盒无花果'],
        answer: [0, 1],
        hint: 'brought forward 表明日期提前了。河岸摊位拒收哪一种玻璃罐？',
        why: '野餐提前到今天。桃子和樱桃已能食用，木盒和矮罐都可归还。野餐队取货时捎来了面包师的留言。',
        words: {
          disregard: '忽略，不再理会',
          ripens: '成熟',
          portions: '食物的份数',
          returnable: '可退还的'
        }
      }
    },
    {
      title: '面包房装车',
      task: '选出面包房的三种水果，从车厢深处排到后门。',
      speaker: '面包师与送货员',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'We need the pears first and the berries last at the bakery. The apples can come between them.',
          'I can only unload through the back door. Whatever goes in first comes out last. Leave the oranges here for the juice stand.'
        ],
        options: ['苹果', '橙子', '梨', '莓果'],
        answer: [3, 0, 2],
        hint: '先排出面包师取货的顺序，再把它倒过来。',
        why: '卸货顺序为梨、苹果、莓果，装车正好相反。搬开留下的橙子，你发现了没署名的第五张订单。',
        words: {
          berries: '莓果',
          between: '在两者之间',
          unload: '卸货',
          stand: '售货摊，juice stand 指果汁摊'
        }
      },
      cet6: {
        lines: [
          'We had planned to bake the berry pies first. The oven is still occupied, though, so start with the apple salad. The pears are for the final batch of pies.',
          'Understood. I will load in reverse order since only the rear door opens. Those oranges belong to the next stall, correct?',
          'Exactly. Leave them on the counter.'
        ],
        options: ['苹果', '橙子', '梨', '莓果'],
        answer: [2, 3, 0],
        hint: '烤箱还在用，最先要的水果变了。最后装上车的才能最先取出。',
        why: '先做苹果沙拉，接着烤莓果派，最后做梨派。梨装最里面，苹果靠车门。橙子底下露出一张匿名订单。',
        words: {
          occupied: '被占用的',
          batch: '一批，此处指一炉烤派',
          reverse: '反向的',
          rear: '后部的'
        }
      }
    },
    {
      title: '无名的第五篮',
      task: '对照舞台账簿，选出匿名客人订的两种水果。',
      speaker: '无名订单与舞台账簿',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'We ordered one fruit for the singers and another for the drummer. The stamp on both tickets matches the picture on our drum.',
          'A leaf is painted on the drum. The tickets for soft pears and dried apples carry leaves. Those for grapes and peaches carry stars.'
        ],
        options: ['软梨', '葡萄', '苹果干', '桃子'],
        answer: [0, 2],
        hint: '找出鼓上的图案，两张凭条要有同一个章。',
        why: '鼓上的叶子图案对应软梨和苹果干。循着鼓点，你找到了忘记署名的乐队。',
        words: {
          drummer: '鼓手',
          tickets: '取货凭条',
          stamp: '印章',
          leaf: '叶子'
        }
      },
      cet6: {
        lines: [
          'Our drummer cannot recall which emblem we chose, but both receipts bore the same one. He is certain that neither order contained dried fruit.',
          'The receipts stamped with a leaf list fresh pears and dried apples. Those stamped with a star list fresh grapes and peaches. One pair belongs to the band and the other to the choir.'
        ],
        options: ['鲜梨', '鲜葡萄', '苹果干', '鲜桃'],
        answer: [1, 3],
        hint: '两张订单要有相同图案，其中一张含果干就得排除整组。',
        why: '叶子章的两张凭条里有一张写着苹果干，乐队要的是盖星星章的鲜葡萄和鲜桃。鼓手朝你挥了挥鼓棒。',
        words: {
          emblem: '徽记，图案',
          recall: '回想起',
          neither: '两者都不',
          receipts: '收据，取货凭条'
        }
      }
    }
  ]
}
