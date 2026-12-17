import { replace, type RewriteExercise, type WritingLevel } from './item'

type Answers = RewriteExercise['answers']

export interface GuidedRewriteLesson {
  id: string
  topic: string
  technique: string
  steps: readonly [RewriteExercise, RewriteExercise, RewriteExercise]
}

interface LessonContent {
  id: string
  topic: string
  technique: string
  source: `${string}[${string}]${string}`
  meaning: string
  word: { answers: Answers; hint: string; explanation: string }
  detail: { meaning: string; task: string; answers: Answers; hint: string; explanation: string }
  structure: { task: string; answers: Answers; cue: string; explanation: string }
}

function lesson({ id, topic, technique, source, meaning, word, detail, structure }: LessonContent): GuidedRewriteLesson {
  const replaceWord = {
    ...replace(source, meaning, word.answers, word.explanation),
    hint: word.hint,
  }
  const marked = replaceWord.target
  const core = marked.before + word.answers[0] + marked.after
  const addDetail = {
    source: core,
    meaning,
    target: { before: `${core.slice(0, -1)} `, original: '', after: '.' },
    task: detail.task,
    hint: detail.hint,
    answers: detail.answers,
    explanation: detail.explanation,
  }
  const changeStructure: RewriteExercise = {
    source: addDetail.target.before + detail.answers[0] + addDetail.target.after,
    meaning: detail.meaning,
    task: structure.task,
    hint: structure.cue,
    answers: structure.answers,
    explanation: structure.explanation,
  }
  return { id, topic, technique, steps: [replaceWord, addDetail, changeStructure] }
}

export const guidedRewrites: Record<WritingLevel, readonly GuidedRewriteLesson[]> = {
  'CET-4': [
    lesson({
      id: 'volunteering', topic: '志愿服务', technique: '方式状语',
      source: 'Students [get] experience.', meaning: '学生获得经验。',
      word: { answers: ['gain', 'acquire'], hint: '表示“获得经验”时，可以用 g 开头的动词。', explanation: 'gain experience 是作文中常用的搭配，表示通过实践逐渐积累经验。' },
      detail: {
        meaning: '学生通过做志愿服务积累经验。', task: '在句末补上“通过做志愿服务”，只填新增的词组。',
        answers: ['by volunteering', 'by doing volunteer work'], hint: '用 by + 动名词说明方式。volunteer 在这里作动词。',
        explanation: 'by volunteering 回答“怎样获得经验”。by 是介词，后面接 volunteering。',
      },
      structure: {
        task: '用 By 开头，把获得经验的方式放到句首。',
        answers: ['By volunteering, students gain experience.', 'By doing volunteer work, students gain experience.', 'By volunteering, students acquire experience.', 'By doing volunteer work, students acquire experience.'],
        cue: 'By + 动名词, 主语 + 谓语 + 宾语。', explanation: '把 by volunteering 移到句首，再用逗号引出原来的主句。这样先交代方法，再写收获。',
      },
    }),
    lesson({
      id: 'exercise', topic: '健康生活', technique: '原因从句',
      source: 'Exercise [helps] students.', meaning: '运动对学生有益。',
      word: { answers: ['benefits'], hint: '试试表示“有益于”的动词 benefit，留意主语的单复数。', explanation: 'benefit 可以直接接受益者。Exercise 在这里指运动，作单数主语。' },
      detail: {
        meaning: '运动对学生有益，因为它能减轻压力。', task: '在句末说明“因为运动能减轻压力”。',
        answers: ['because it reduces stress', 'because exercise reduces stress', 'because it relieves stress'],
        hint: '用 because 引出原因，it 可以指代 exercise。', explanation: 'because it reduces stress 补出了有益的具体原因。',
      },
      structure: {
        task: '用 Because 开头，先写原因，再写运动对学生有益。',
        answers: ['Because exercise reduces stress, it benefits students.', 'Because it reduces stress, exercise benefits students.', 'Because exercise relieves stress, it benefits students.'],
        cue: 'Because + 原因从句, 结果。', explanation: '把 because 从句移到句首并加逗号。用 exercise 先说清对象，主句里就可以用 it 接上。',
      },
    }),
    lesson({
      id: 'library', topic: '校园学习', technique: '目的状语',
      source: 'Students [go to] the library.', meaning: '学生去图书馆。',
      word: { answers: ['visit'], hint: '找一个以 v 开头、可以直接接地点的动词。', explanation: 'visit 后可以直接接地点，visit the library 表示去图书馆。' },
      detail: {
        meaning: '学生去图书馆准备考试。', task: '补上学生去图书馆的目的“准备考试”。',
        answers: ['to prepare for exams', 'to study for exams', 'to revise for exams'],
        hint: '用 to + 动词原形表示目的。prepare for exams 是“准备考试”。', explanation: 'to prepare for exams 回答“为什么去图书馆”。',
      },
      structure: {
        task: '用 To 开头，把目的提前，再说明学生去哪里。',
        answers: ['To prepare for exams, students visit the library.', 'To study for exams, students visit the library.', 'To revise for exams, students visit the library.'],
        cue: 'To + 动词原形 …, 主语 + 谓语。', explanation: '句首的 to prepare for exams 说明目的，主句的 students 同时是备考的人。',
      },
    }),
    lesson({
      id: 'bus', topic: '公共交通', technique: '让步从句',
      source: 'The bus service [stayed] reliable.', meaning: '公交服务一直很可靠。',
      word: { answers: ['remained'], hint: '用 remain 表示“保持”，留意原句是过去时。', explanation: 'remain 可作系动词，后接 reliable 这样的形容词。' },
      detail: {
        meaning: '尽管下雪，公交服务仍然可靠。', task: '补上“尽管下雪”这个不利情形。',
        answers: ['despite the snow', 'in spite of the snow', 'despite the snowfall'],
        hint: '用 despite 加一个名词或名词短语。', explanation: 'despite the snow 指出一个不利条件，突出公交服务依然可靠。',
      },
      structure: {
        task: '把关于雪的部分改成 Although 开头的从句。',
        answers: ['Although it snowed, the bus service remained reliable.', 'Although it was snowing, the bus service remained reliable.'],
        cue: 'Although + 主语 + 谓语, 主句。下雪可以用 it 作主语。',
        explanation: 'despite 后接名词短语。although 后有主语和谓语，it snowed 就构成完整的从句。',
      },
    }),
    lesson({
      id: 'study-app', topic: '数字学习', technique: '被动语态',
      source: 'The app [keeps] study notes.', meaning: '这个应用保存学习笔记。',
      word: { answers: ['stores', 'saves'], hint: '用 store 表示“存储”，留意主语是 The app。', explanation: 'store study notes 强调把笔记保存在设备或应用里。' },
      detail: {
        meaning: '这个应用保存学习笔记，方便学生以后复习。', task: '补上保存笔记的目的“方便学生以后复习”。',
        answers: ['for later review', 'for future review'], hint: '用 for + 名词。这里的 review 表示复习。',
        explanation: 'for later review 用三个词补充了保存笔记的用途。',
      },
      structure: {
        task: '用 Study notes 开头，改成被动语态。',
        answers: ['Study notes are stored in the app for later review.', 'Study notes are stored by the app for later review.', 'Study notes are saved in the app for later review.', 'Study notes are stored in the app for future review.'],
        cue: 'Study notes + be 动词 + 过去分词 + 地点或执行者 + 用途。',
        explanation: '句子的关注点换成 study notes。复数主语用 are，后接过去分词 stored。',
      },
    }),
    lesson({
      id: 'book-club', topic: '阅读活动', technique: '定语从句',
      source: 'The school [started] a book club.', meaning: '学校创办了一个读书会。',
      word: { answers: ['launched', 'established', 'founded'], hint: '用 launch 表示启动一项活动，留意时态。', explanation: 'launch a book club 强调学校发起了一项有组织的活动。' },
      detail: {
        meaning: '学校为新生创办了一个读书会。', task: '在句末补上读书会的服务对象“为新生”。',
        answers: ['for new students', 'for first-year students'], hint: '用 for 引出活动面向的人群。', explanation: 'for new students 说明这个读书会面向哪些学生。',
      },
      structure: {
        task: '用 that 引导定语从句，说明读书会面向新生。',
        answers: ['The school launched a book club that is open to new students.', 'The school launched a book club that welcomes new students.', 'The school launched a book club that is open to first-year students.', 'The school established a book club that welcomes new students.'],
        cue: '… a book club + that + 谓语，that 指代前面的 book club。',
        explanation: 'that is open to new students 紧跟 book club，说明这个读书会面向新生。',
      },
    }),
  ],
  'CET-6': [
    lesson({
      id: 'data', topic: '研究数据', technique: '分词结构',
      source: 'The team [checked] the data.', meaning: '团队核查了数据。',
      word: { answers: ['verified'], hint: '用 verify 表达“证实数据的准确性”，保留过去时。', explanation: 'verify the data 强调核实数据的准确性。verify 的过去式是 verified。' },
      detail: {
        meaning: '团队在发表报告前核实了数据。', task: '补上核查发生的时间“在发表报告之前”。',
        answers: ['before publishing the report', 'before releasing the report', 'before the report was published'],
        hint: '两个动作是同一团队完成的，可写 before + 动名词。', explanation: 'before publishing the report 清楚地说明了核查与发表的先后顺序。',
      },
      structure: {
        task: '用 Having 开头，先说明核查已完成，再写团队发表了报告。',
        answers: ['Having verified the data, the team published the report.', 'Having verified the data, the team released the report.'],
        cue: 'Having + 过去分词 …, 同一个主语 + 后发生的动作。',
        explanation: 'Having verified 表示先完成核实。逗号后的 the team 同时也是核实数据的人。',
      },
    }),
    lesson({
      id: 'survey', topic: '社会调查', technique: 'Only 倒装',
      source: 'The survey [showed] a gap.', meaning: '调查显示出一个差距。',
      word: { answers: ['revealed', 'indicated'], hint: '用 reveal 表达“揭示”，留意过去时。', explanation: 'reveal a gap 可用于描述调查或数据揭示的差距。' },
      detail: {
        meaning: '直到更多人参与回答，调查才揭示出差距。', task: '补上“直到更多人回答后才显示”。',
        answers: ['only after more people responded', 'only after more people answered'],
        hint: '用 only after 引出“更多人作出回应”这个条件。', explanation: 'only after 强调“直到那时才发生”，给发现差距加上了时间限制。',
      },
      structure: {
        task: '把 Only after 部分放到句首，并调整主句语序。',
        answers: ['Only after more people responded did the survey reveal a gap.', 'Only after more people answered did the survey reveal a gap.', 'Only after more people responded did the survey indicate a gap.'],
        cue: 'Only after + 从句 + did + 主语 + 动词原形。',
        explanation: '倒装发生在主句。did 承担过去时，reveal 恢复原形，only after 后仍用正常语序。',
      },
    }),
    lesson({
      id: 'funding', topic: '项目管理', technique: 'What 主语从句',
      source: 'Stable funding [supports] projects.', meaning: '稳定的资金支持项目运行。',
      word: { answers: ['sustains'], hint: '用 sustain 表示“使持续下去”，注意单数主语。', explanation: 'sustain projects 强调资金让项目得以持续。' },
      detail: {
        meaning: '在经济低迷期，稳定的资金维持项目运行。', task: '补上“在经济低迷期”这个背景。',
        answers: ['during downturns', 'during economic downturns', 'in economic downturns'],
        hint: '用 during 引出一段时间，downturn 表示低迷期。', explanation: 'during downturns 缩小了论述范围，说明何时尤其需要稳定资金。',
      },
      structure: {
        task: '用 What 开头，把 stable funding 放到句末强调。',
        answers: ['What sustains projects during downturns is stable funding.', 'What sustains projects during economic downturns is stable funding.', 'What sustains projects in economic downturns is stable funding.'],
        cue: 'What + 动词 + 宾语 + 时间状语 + is + 要强调的事物。',
        explanation: 'What sustains projects during downturns 整体作主语，is 后的 stable funding 回答“什么能维持项目”。',
      },
    }),
    lesson({
      id: 'fuel', topic: '能源成本', technique: '条件倒装',
      source: 'Costs will [go up].', meaning: '成本将会上升。',
      word: { answers: ['rise', 'increase'], hint: '用 r 开头的一个动词表示“上升”。', explanation: 'rise 可作不及物动词，直接用于 costs will rise，适合描述成本变化。' },
      detail: {
        meaning: '如果燃油价格上涨，成本就会上升。', task: '补上条件“如果燃油价格上涨”。',
        answers: ['if fuel prices increase', 'if fuel prices rise', 'if fuel prices go up'],
        hint: '用 if 引出条件，条件从句用一般现在时。', explanation: 'if fuel prices increase 说明成本上升取决于哪项变化。',
      },
      structure: {
        task: '用 Should 开头，改写这一假设条件。',
        answers: ['Should fuel prices increase, costs will rise.', 'Should fuel prices rise, costs will increase.', 'Should fuel prices rise, costs will rise.', 'Should fuel prices increase, costs will increase.'],
        cue: 'Should + 主语 + 动词原形, 主句。这里的 should 用来引出假设。',
        explanation: 'Should fuel prices increase 相当于 If fuel prices should increase，适合正式讨论可能发生的情况。',
      },
    }),
    lesson({
      id: 'tablet-loans', topic: '教育资源', technique: '介词与定语从句',
      source: 'The library [started] a service.', meaning: '图书馆推出了一项服务。',
      word: { answers: ['introduced', 'launched'], hint: '用 introduce 表达“推出一项新服务”。', explanation: 'introduce a service 指向现有用户推出一项新服务，动词用过去式。' },
      detail: {
        meaning: '图书馆推出了一项让学生借平板的服务。', task: '补上“让学生借平板电脑”这一服务内容。',
        answers: ['that lets students borrow tablets', 'that allows students to borrow tablets'],
        hint: '用 that 修饰 service。let someone do 表示“让某人可以做某事”。',
        explanation: 'that lets students borrow tablets 说明服务提供的具体机会。',
      },
      structure: {
        task: '使用 through which，突出学生通过这项服务借平板。',
        answers: ['The library introduced a service through which students can borrow tablets.', 'The library introduced a service through which students could borrow tablets.', 'The library launched a service through which students can borrow tablets.'],
        cue: '… a service + through which + 主语 + 谓语。',
        explanation: 'which 指代 a service，through 表示“通过”。两者连在一起，引出学生通过服务可以做的事。',
      },
    }),
    lesson({
      id: 'limited-funding', topic: '资源限制', technique: 'as 让步从句',
      source: 'The team [finished] the project.', meaning: '团队完成了项目。',
      word: { answers: ['completed'], hint: '试用 complete 表达“把项目做完”，注意过去时。', explanation: 'complete a project 突出项目已经完成，常见于报告与总结。' },
      detail: {
        meaning: '尽管资金有限，团队还是完成了项目。', task: '补上“尽管资金有限”这个背景。',
        answers: ['despite limited funding', 'in spite of limited funding'],
        hint: '用 despite 表示“尽管”，后接名词短语。', explanation: 'despite limited funding 补充了团队克服的限制。',
      },
      structure: {
        task: '用 Limited as 开头，把资金有限写成让步从句。',
        answers: ['Limited as its funding was, the team completed the project.', 'Limited as the funding was, the team completed the project.'],
        cue: '形容词 + as + 主语 + be 动词, 主句。',
        explanation: 'Limited as its funding was 相当于 Although its funding was limited，把 limited 提前后突出了限制。',
      },
    }),
  ],
}
