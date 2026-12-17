import type { Book } from '@/composables/vocabSession'
import { sentenceKey } from '@/utils/sentenceCloze'

export interface ClozeSentence {
  book: Book
  before: string
  answer: string
  after: string
  chinese: string
  alternatives?: readonly string[]
  publishedKey?: string
}

type MarkedSentence = `${string}[${string}]${string}`

function splitPrompt(marked: MarkedSentence) {
  const start = marked.indexOf('[')
  const end = marked.indexOf(']', start)
  return { before: marked.slice(0, start), answer: marked.slice(start + 1, end), after: marked.slice(end + 1) }
}

function sentence(book: Book, prompt: MarkedSentence, chinese: string, alternatives?: string[], firstPublished?: MarkedSentence): ClozeSentence {
  // Earlier versions saved practice history by the original wording and blank position.
  const publishedKey = firstPublished && sentenceKey(splitPrompt(firstPublished))
  return { book, ...splitPrompt(prompt), chinese, alternatives, publishedKey }
}

export const sentenceBank: readonly ClozeSentence[] = [
  sentence('cet4', 'We took travel costs into [account] when choosing a hotel.', '选酒店时，我们把交通费用也考虑了进去。', ['consideration'],
    'We took the cost of transport into [account] before choosing a hotel.'),
  sentence('cet4', 'Could you give me a [hand] with this suitcase?', '你能搭把手，帮我搬一下这个箱子吗？'),
  sentence('cet4', 'The survey revealed a widening [gap] between urban and rural incomes.', '调查显示，城乡收入差距正在扩大。', ['disparity', 'divide']),
  sentence('cet4', 'Keep the [receipt] in case you return the jacket.', '请留好小票，以便需要时退掉这件夹克。', undefined,
    'Please keep the [receipt] in case you need to return the jacket.'),
  sentence('cet4', 'All first-year students have free [access] to the online library.', '所有大一学生都可以免费使用这个在线图书馆。'),
  sentence('cet4', 'The two reports reached opposite [conclusions] despite using the same data.', '两份报告使用了相同的数据，却得出了相反的结论。'),
  sentence('cet4', 'I nearly missed my stop because I lost [track] of time.', '我忘了看时间，差点坐过站。'),
  sentence('cet4', 'Our tutor taught us to [distinguish] fact from opinion.', '导师教我们区分事实和观点。', ['separate', 'differentiate', 'tell'],
    'The tutor asked us to [distinguish] fact from opinion when reading the article.'),
  sentence('cet4', 'The figures are expressed as a [percentage] of the total budget.', '这些数字以占总预算的百分比表示。', ['proportion']),
  sentence('cet4', 'I can pick you up on my [way] home from work.', '我下班回家的路上可以顺道接你。'),
  sentence('cet4', 'You need written [permission] from the author to reproduce this photograph.', '要复制这张照片，你需要获得作者的书面许可。', ['consent', 'authorization', 'authorisation', 'approval']),
  sentence('cet4', 'The conclusion is based on direct [evidence] from several independent studies.', '这一结论基于多项独立研究提供的直接证据。'),
  sentence('cet4', 'The concert was called [off] because the roof was damaged.', '由于屋顶受损，音乐会被取消了。'),
  sentence('cet4', 'The new timetable takes [effect] when the autumn term begins.', '新课表从秋季学期开学时生效。', undefined,
    'The new timetable will take [effect] at the start of next term.'),
  sentence('cet4', 'Please keep an [eye] on my bag while I pay.', '我付款时，请帮我照看一下包。', undefined,
    'Would you mind keeping an [eye] on my bag while I buy a ticket?'),
  sentence('cet4', 'She tries to [strike] a balance between work and study.', '她努力在工作和学习之间找到平衡。', ['find', 'achieve', 'maintain', 'keep'],
    'Many students find it hard to [strike] a balance between work and study.'),
  sentence('cet4', 'The survey was [anonymous], so nobody had to sign it.', '这次调查采用匿名方式，谁也不用署名。', undefined,
    'The questionnaire was [anonymous], so nobody had to write down their name.'),
  sentence('cet4', 'Tell me in [advance] if you need a lift home.', '如果需要搭车回家，请提前告诉我。', undefined,
    'Let me know in [advance] if you need a lift to the station.'),
  sentence('cet4', 'Students are encouraged to take the [initiative] in group discussions.', '我们鼓励学生在小组讨论中掌握主动权。', ['lead']),
  sentence('cet4', 'The evidence is [consistent] with her account of the accident.', '证据与她对这起事故的描述相符。', ['compatible'],
    'The two accounts are [consistent] with each other on every important detail.'),
  sentence('cet4', 'I finally got in [touch] with the landlord this morning.', '我今天早上终于和房东联系上了。', ['contact'],
    'I have been trying to get in [touch] with the landlord all morning.'),
  sentence('cet4', 'The scholarship covers living [expenses] such as rent and food.', '这项奖学金涵盖房租和伙食等生活开支。', ['costs', 'expenditures'],
    'The scholarship covers tuition fees but excludes living [expenses] such as rent.'),
  sentence('cet4', 'The researchers selected participants at [random] to avoid favouring any group.', '研究人员随机挑选参与者，以免偏向任何群体。'),
  sentence('cet4', 'Could we put [off] the meeting until you feel better?', '我们能把会议推迟到你好些的时候吗？'),
  sentence('cet4', 'Every volunteer should be [familiar] with the fire safety rules.', '每位志愿者都应该熟悉消防安全规定。', ['acquainted', 'conversant'],
    'All volunteers must be [familiar] with the safety procedures before the event.'),
  sentence('cet4', 'The small sample was a major [limitation] of the study.', '这项研究的一大局限是样本太小。', ['weakness', 'shortcoming', 'drawback', 'constraint'],
    'The authors acknowledge one major [limitation] of their study: the sample was small.'),
  sentence('cet4', 'We missed our [connection] in York because our train was late.', '我们的列车晚点了，没赶上在约克换乘的那班车。', ['train'],
    'Our train is running late, so we may miss our [connection] in York.'),
  sentence('cet4', 'You can [renew] your library loan online for another week.', '你可以在网上把图书续借一周。', ['extend'],
    'You can [renew] the loan online to keep the book for another week.'),
  sentence('cet4', 'Do you happen to have any [change] for the parking meter?', '你手头刚好有投停车计时器用的零钱吗？', ['coins']),
  sentence('cet4', 'My roommates and I take [turns] cooking dinner after class.', '下课后，我和室友们轮流做晚饭。', undefined,
    'We take [turns] cooking dinner so that everyone gets a night off.'),
  sentence('cet4', 'Student feedback helped us [revise] the first draft before publication.', '学生的反馈帮我们在出版前修订了初稿。', ['edit', 'improve', 'refine', 'update', 'rewrite'],
    'Feedback from students helped us [revise] the first draft of the handbook.'),
  sentence('cet4', 'Saving the old bridge remains a [priority] for local residents.', '对当地居民来说，保护老桥依然是要优先考虑的事。', undefined,
    'Keeping the old bridge was a [priority] for residents, who put it first on their list.'),

  sentence('cet6', 'The editor struggled to [reconcile] the two conflicting eyewitness accounts.', '编辑很难让两位目击者相互矛盾的叙述吻合。', ['harmonise', 'harmonize'],
    'The editor struggled to [reconcile] the two eyewitness accounts until she realised that they described different moments.'),
  sentence('cet6', 'You can claim [reimbursement] for travel by submitting your receipts.', '提交票据后，你就可以申请报销交通费。', ['repayment', 'compensation'],
    'You can claim [reimbursement] for the train fare, provided you enclose the original ticket with your application.'),
  sentence('cet6', 'We found a [discrepancy] between the invoice and bank statement.', '我们发现发票和银行对账单上的金额不一致。', ['mismatch', 'difference', 'disparity'],
    'The auditor noticed a [discrepancy] between the amount on the invoice and the sum that had actually left the account.'),
  sentence('cet6', 'Extra evening buses could [alleviate] overcrowding on the last train.', '夜间加开公交车可以缓解末班列车的拥挤。', ['ease', 'reduce', 'relieve', 'mitigate'],
    'Extending the evening bus service could [alleviate] overcrowding on the last train without requiring a new railway line.'),
  sentence('cet6', 'The mediator remained [impartial] despite pressure from both sides.', '尽管双方都在施压，调解员仍保持公正。', ['neutral', 'unbiased', 'objective', 'fair'],
    'The tenant and the landlord wanted a mediator who would remain [impartial] even under pressure from either side.'),
  sentence('cet6', 'The author draws a [parallel] between language and music.', '作者把语言和音乐作了类比。', ['comparison'],
    'The article draws a [parallel] between learning a language and learning an instrument.'),
  sentence('cet6', 'These findings remain [tentative] until a larger study confirms them.', '在更大规模的研究证实之前，这些发现仍是初步的。', ['provisional', 'preliminary', 'uncertain', 'unconfirmed'],
    'With only twelve responses so far, the researchers stressed that their conclusions were [tentative] and might change as more replies came in.'),
  sentence('cet6', 'Check whether this software is [compatible] with our existing equipment.', '请检查这款软件是否和现有设备兼容。', undefined,
    'Before signing the contract, we checked whether the new software was [compatible] with the machines we already owned.'),
  sentence('cet6', 'The proposed rent increase came under [scrutiny] from local residents.', '当地居民仔细审查了涨租提议。', ['examination', 'review', 'inspection'],
    'The proposed rent increase came under close [scrutiny] after residents questioned the figures on which it was based.'),
  sentence('cet6', 'The notice was [ambiguous] about which registration deadline applied.', '通知对适用哪个报名截止日期说得含糊不清。', ['unclear', 'vague', 'imprecise'],
    'Because either deadline could apply to returning students, the notice was [ambiguous] about when they had to register.'),
  sentence('cet6', 'Lower rent could [offset] the extra cost of commuting daily.', '较低的房租或许能抵消每天通勤多出的费用。', ['cover', 'counterbalance', 'balance'],
    'The cheaper rent farther from campus would barely [offset] the extra cost of taking two buses each day.'),
  sentence('cet6', 'Old paintings are especially [vulnerable] to damage in damp rooms.', '老画作在潮湿的房间里尤其容易受损。', ['susceptible', 'exposed'],
    'Since the repairs would leave the roof open overnight, the paintings were particularly [vulnerable] to damage from sudden rain.'),
  sentence('cet6', 'The engineers tested a working [prototype] before starting mass production.', '工程师在量产前测试了一个能运转的原型。', ['model'],
    'The team built a working [prototype] before putting the device into production.'),
  sentence('cet6', 'The pass covers three [consecutive] days from your first visit.', '这张通票从你首次到访起，连续三天有效。', ['successive', 'straight'],
    'The pass is valid for three [consecutive] days, so you cannot count Friday and Sunday while skipping Saturday.'),
  sentence('cet6', 'A new battery cannot fix the [underlying] electrical fault.', '换新电池无法解决电路的根本故障。', ['fundamental', 'root', 'basic'],
    'Replacing the battery silenced the warning briefly, but it did nothing to address the [underlying] fault in the charging circuit.'),
  sentence('cet6', 'Visitor numbers [fluctuate] as rough weather disrupts the ferry service.', '恶劣天气扰乱渡轮班次，游客人数也随之波动。', ['vary'],
    'Because ferry services depend on the weather, daily visitor numbers tend to [fluctuate] even during the holiday season.'),
  sentence('cet6', 'A delayed shipment seemed a [plausible] explanation for the empty shelves.', '货架空空，发货延迟似乎是个说得通的解释。', ['credible', 'reasonable', 'convincing', 'believable'],
    'The delayed delivery seemed a [plausible] explanation for the empty shelves until the records showed that the goods had arrived on time.'),
  sentence('cet6', 'Part-time workers are [eligible] for the same travel allowance.', '兼职员工也有资格领取同样的交通补贴。', ['qualified'],
    'Although Mei works fewer hours in winter, she remains [eligible] for the travel allowance because it is based on annual earnings.'),
  sentence('cet6', 'The new measurements [contradict] the claim that temperatures never rose.', '新的测量结果与气温从未上升的说法相矛盾。', ['refute', 'disprove', 'undermine', 'challenge', 'invalidate'],
    'Even one reliable reading above thirty degrees would [contradict] the claim that the room never grew warmer than twenty-five.'),
  sentence('cet6', 'The essay makes a clear [distinction] between correlation and causation.', '这篇文章明确区分了相关性与因果关系。', ['differentiation'],
    'The essay should make a clear [distinction] between a cause and a correlation.'),
  sentence('cet6', 'The price difference was [negligible] at just one cent.', '两者只差一分钱，价差几乎可以忽略。', ['insignificant', 'minimal', 'marginal', 'tiny'],
    'When the delivery charge was spread across four hundred orders, its effect on the price of each item was [negligible] compared with the rise in material costs.'),
  sentence('cet6', 'We need your [explicit] consent before publishing your photograph.', '我们要先征得你的明确同意，才能发布你的照片。', ['express', 'affirmative'],
    'The form requires your [explicit] consent, so leaving the box blank does not count as agreeing to the use of your photo.'),
  sentence('cet6', 'We scheduled the repairs to [coincide] with the school holidays.', '我们特意把维修安排在学校放假期间。', ['overlap', 'align', 'correspond'],
    'The maintenance team scheduled the bridge closure to [coincide] with the school holidays, when fewer buses use the crossing.'),
  sentence('cet6', 'Please [rectify] the billing error before sending the final invoice.', '请在寄出最终发票前纠正账单上的错误。', ['correct', 'fix', 'remedy', 'resolve'],
    'Please give us a chance to [rectify] the billing error before you pay the balance shown on the statement.'),
  sentence('cet6', 'Without maintenance, road conditions may [deteriorate] rapidly during winter.', '如果缺乏养护，路况可能在冬季迅速恶化。', ['worsen', 'decline'],
    'Unless the roof is sealed before winter, the condition of the old maps stored upstairs will [deteriorate] as the room grows damper.'),
  sentence('cet6', 'Shopkeepers feared the [adverse] effects of closing the main road.', '店主们担心关闭主干道会带来不利影响。', ['negative', 'harmful', 'detrimental', 'damaging'],
    'Several stallholders opposed the proposed road closure, citing its potentially [adverse] effect on deliveries during the busiest trading hours.'),
  sentence('cet6', 'The drop in energy use can be [attributed] to better insulation.', '能耗下降可以归因于保温措施的改善。', ['ascribed', 'credited', 'traced']),
  sentence('cet6', 'Applicants below the income [threshold] can receive a housing grant.', '收入低于规定门槛的申请人可以领取住房补助。', ['limit', 'cutoff', 'cut-off'],
    'Students whose income falls just below the published [threshold] qualify for the grant even if the difference is only one pound.'),
  sentence('cet6', 'Linking the databases made it [redundant] to enter addresses twice.', '数据库连通后，同一地址填两遍就成了多余的步骤。', ['unnecessary', 'superfluous'],
    'Once the databases were linked, entering the same address on a second form became [redundant] because the system could copy it automatically.'),
  sentence('cet6', 'The festival created [unprecedented] demand for rooms across the town.', '节庆期间，全镇的客房需求达到了前所未有的水平。', ['record', 'unparalleled', 'unmatched'],
    'With attendance double the previous record, the festival created [unprecedented] demand for rooms in the small seaside town.'),
  sentence('cet6', 'His weekly visits carried an [implicit] promise of continued support.', '他每周都来探望，这暗含着会继续支持对方的承诺。', ['implied', 'unspoken', 'unstated', 'unwritten'],
    'His offer to meet once a week carried an [implicit] promise of support, although he never made that promise in words.'),
  sentence('cet6', 'They booked [adjacent] rooms to stay close to their grandparents.', '为了住在祖父母旁边，他们订了相邻的客房。', ['adjoining', 'neighbouring', 'neighboring', 'connecting'],
    'When making the booking, we asked for two [adjacent] rooms so that we could check on our grandparents without crossing the corridor.'),
]
