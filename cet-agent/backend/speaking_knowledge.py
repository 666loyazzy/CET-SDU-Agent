"""English pronunciation teaching evidence, not a classroom or medical diagnosis."""

COACH_GUIDES = {
    "word_stress": {
        "id": "word_stress",
        "title": "单词重音：让关键音节更充分",
        "example": "PREsent / preSENT",
        "explanation": "重音是词内音节的相对突出，不是单纯大声。练习时结合元音时长、清晰度、相对能量和音高，先确认当前词义与目标音节。",
        "steps": [
            "先听示范，标出要突出的音节。",
            "轻读非重读音节，让目标元音读得充分。",
            "固定音量录三遍，对比元音时长和能量，再回听。",
        ],
        "sources": [
            {
                "title": "British Council · Word stress",
                "url": "https://learnenglishteens.britishcouncil.org/exams/grammar-vocabulary-exams/how-do-you-pronounce-it",
            }
        ],
    },
    "sentence_stress": {
        "id": "sentence_stress",
        "title": "句子重音：把对比信息说清楚",
        "example": "I wanted the BLUE one.",
        "explanation": "句子中突出的词与想表达的信息有关。同一句话可以突出不同词；本题只检验给定语境下的目标词。数字能量只是线索，不能独立判断交流是否自然。",
        "steps": [
            "读题目语境，想清楚你在纠正什么信息。",
            "让目标词突出，周围词保持自然连贯。",
            "分别突出两个不同的词并回听，观察意思怎样变化。",
        ],
        "sources": [
            {
                "title": "British Council · English sentence stress",
                "url": "https://www.teachingenglish.org.uk/professional-development/teachers/knowing-subject/english-sentence-stress",
            }
        ],
    },
    "intonation": {
        "id": "intonation",
        "title": "语调：在指定语境中练习收尾",
        "example": "A statement. ↘ / A confirmation? ↗",
        "explanation": "语调通过音高走势帮助组织信息、表达态度。升降不能机械对应所有句型；按照本题给定语境练习，不把一种走势当作所有英语表达的唯一答案。",
        "steps": [
            "先听完整句子和语境，不只模仿最后一个音。",
            "用手势配合目标升降，保持舒适音量和自然音域。",
            "观察收尾半音变化并回听，不在缺失 F0 处补画曲线。",
        ],
        "sources": [
            {
                "title": "British Council · Stress and intonation classroom videos",
                "url": "https://www.teachingenglish.org.uk/professional-development/teachers/managing-lesson/teaching-speaking-unit-4-stress-and-intonation",
            }
        ],
    },
    "rhythm": {
        "id": "rhythm",
        "title": "节奏与意群：把信息组织成块",
        "example": "When you finish | please call me.",
        "explanation": "把语义相关的词连成意群，在信息边界做自然分隔。停顿、延长和重音都可能帮助分组；清辅音没有 F0，并不自动代表停顿。",
        "steps": [
            "按意思划分意群，先慢速连贯地读。",
            "只调整目标边界，意群内部不要逐词停顿。",
            "对照真实时长与 RMS 曲线，回听边界是否自然。",
        ],
        "sources": [
            {
                "title": "British Council · Rhythm",
                "url": "https://www.teachingenglish.org.uk/professional-development/teachers/knowing-subject/rhythm",
            }
        ],
    },
}
