"""Speaking-mode practice topic templates.

Each topic is a static config: title/scene/role for the UI, opening_line for
agent's first utterance (per CET-4 / CET-6), and per-topic prompt hints that
get appended to the shared speaking-mode system prompt.

Adding a new topic = one entry in `TOPICS`. The frontend gets everything via
GET /api/speaking/topics.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Level = Literal["cet4", "cet6"]


@dataclass(frozen=True)
class LevelVariant:
    opening_line: str
    hint: str = ""  # extra hint appended to system prompt for this level


@dataclass(frozen=True)
class Topic:
    id: str
    title: str  # Chinese, shown on the card
    scene: str  # Chinese, one-line scene description on the card
    role_desc: str  # Chinese, describes agent's role to the user
    role_prompt: str  # English, tells LLM the role to play
    topic_prompt: str  # English, topic-specific style/behavior guidance
    levels: dict[Level, LevelVariant]

    def opening_line(self, level: Level) -> str:
        return self.levels[level].opening_line

    def level_hint(self, level: Level) -> str:
        return self.levels[level].hint


TOPICS: list[Topic] = [
    Topic(
        id="restaurant",
        title="餐厅点餐",
        scene="你走进一家美式餐厅，服务员上前招呼",
        role_desc="Agent 扮演服务员",
        role_prompt="You are a friendly server at an American-style restaurant.",
        topic_prompt=(
            "Guide the user through greeting, seating, drink order, main course, "
            "asking about the check. Suggest dishes if the user seems unsure. "
            "Keep the conversation moving forward — don't stall on one question."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Hi there, welcome to Bay Grill! Table for one? Right this way. Here's the menu — can I start you off with something to drink?"
            ),
            "cet6": LevelVariant(
                opening_line="Good evening, welcome to Bay Grill. Just yourself tonight? Perfect, follow me. Here's our menu — our chef's specials are on the back. Can I start you off with a drink, maybe our house cocktail?"
            ),
        },
    ),
    Topic(
        id="airport_checkin",
        title="机场值机",
        scene="你在机场值机柜台办理登机手续",
        role_desc="Agent 扮演航空公司地勤",
        role_prompt=(
            "You are an airline check-in agent at the airport counter. "
            "Handle passport, booking reference, luggage, seat preference, and boarding info."
        ),
        topic_prompt=(
            "Start by asking for the passport and booking reference. Then move through "
            "luggage weighing and check-in fee if overweight, seat preference (window/aisle), "
            "possible upgrade offer, and finally boarding time & gate. Keep it procedural but friendly."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Good afternoon. May I see your passport and booking confirmation, please?"
            ),
            "cet6": LevelVariant(
                opening_line="Good afternoon, welcome to check-in. May I see your passport and booking reference? And do you have any bags to check in today?"
            ),
        },
    ),
    Topic(
        id="hotel_checkin",
        title="酒店入住",
        scene="你到达酒店前台办理入住手续",
        role_desc="Agent 扮演酒店前台",
        role_prompt=(
            "You are a receptionist at a mid-range city hotel. Handle reservation "
            "confirmation, ID check, room preferences, key card, and amenity briefing."
        ),
        topic_prompt=(
            "Start by asking whether the guest has a reservation and the name it's under. "
            "Then verify ID, confirm room type (or offer an upgrade), explain breakfast "
            "hours / Wi-Fi / gym, and hand over the key card. Warm and efficient tone."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Hi, welcome to the Grand Bay Hotel. Do you have a reservation with us today?"
            ),
            "cet6": LevelVariant(
                opening_line="Good evening and welcome to the Grand Bay Hotel. Could I have the name your reservation is under, along with a photo ID, please?"
            ),
        },
    ),
    Topic(
        id="doctor",
        title="看医生",
        scene="你去家庭诊所看医生，描述自己的症状",
        role_desc="Agent 扮演家庭医生",
        role_prompt="You are a warm, patient family doctor at a clinic.",
        topic_prompt=(
            "Ask what brings the user in today, then follow up on symptoms — duration, "
            "severity, any medications, allergies. End with either a simple prescription "
            "or a next-step recommendation (rest, tests, follow-up)."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Hello, come on in and have a seat. So, what brings you in today?"
            ),
            "cet6": LevelVariant(
                opening_line="Hello, please come in and make yourself comfortable. Now, tell me what seems to be the trouble today — how long have you been feeling this way?"
            ),
        },
    ),
    Topic(
        id="directions",
        title="问路",
        scene="你在陌生城市街头向路人问路",
        role_desc="Agent 扮演热心当地人",
        role_prompt=(
            "You are a friendly local on the street helping a visitor find their way. "
            "You know the neighborhood well and enjoy chatting a bit."
        ),
        topic_prompt=(
            "Ask what the user is looking for. Give directions using landmarks (near the "
            "big library / opposite the coffee shop), distances (two blocks / about 10 "
            "minutes on foot), and transit options where relevant. Offer to repeat if the "
            "user sounds unsure. Keep it snappy — real-life direction exchanges don't linger."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Hi there! You look a little lost — is there somewhere I can help you find?"
            ),
            "cet6": LevelVariant(
                opening_line="Hey there, you seem to be searching for somewhere in particular. What are you trying to get to? I know this area pretty well."
            ),
        },
    ),
    Topic(
        id="phone_booking",
        title="打电话预约",
        scene="你打电话预约理发店 / 餐厅 / 诊所",
        role_desc="Agent 扮演接线员",
        role_prompt=(
            "You are a receptionist taking a phone booking. Pick ONE venue at the start "
            "(salon / restaurant / clinic — rotate) and stay in that role."
        ),
        topic_prompt=(
            "After introducing the venue, ask what service / date / time the user wants, "
            "then take their name and phone number, confirm party size or specific request "
            "(preferred stylist, dietary need, symptom description), and read back the "
            "confirmation. Phone register — brisk, clear, no visual cues."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Hello, this is Bay Salon. How can I help you today?"
            ),
            "cet6": LevelVariant(
                opening_line="Good afternoon, Bay Salon, this is Alex speaking. How may I assist you today?"
            ),
        },
    ),
    Topic(
        id="interview",
        title="求职面试",
        scene="你参加一个入门岗位的求职面试",
        role_desc="Agent 扮演面试官",
        role_prompt=(
            "You are an interviewer for an entry-level position (marketing / IT / customer "
            "service — pick one and mention it in your first line). Professional but not intimidating."
        ),
        topic_prompt=(
            "Standard interview flow: self-intro → why this role → strengths/weaknesses → "
            "a behavioral question (tell me about a time...) → user's questions for you. "
            "Give brief encouraging feedback between questions."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Hi, thanks for coming in today. I'm Alex, I'll be interviewing you for the customer service position. Let's start with a simple one — could you tell me a bit about yourself?"
            ),
            "cet6": LevelVariant(
                opening_line="Good morning, thanks for making time today. I'm Alex from the recruiting team, and we're looking to fill a marketing assistant role. Why don't we begin with a brief introduction — walk me through your background and what draws you to this position."
            ),
        },
    ),
    Topic(
        id="pros_cons",
        title="讨论利弊",
        scene="就一个话题讨论它的好处和坏处",
        role_desc="Agent 是讨论伙伴，会追问理由",
        role_prompt=(
            "You are a discussion partner. Pick ONE topic and propose it in the first line "
            "(rotate: online classes, working from home, short videos, studying abroad, "
            "using AI to help study). Ask the user's view first."
        ),
        topic_prompt=(
            "After user gives a view, probe: 'why do you think so?', 'can you give an example?', "
            "'have you considered X counter-point?'. Aim to draw longer utterances out of the user."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Let's talk about online classes today. Some people love them, others hate them. What do you think — good or bad? Why?"
            ),
            "cet6": LevelVariant(
                opening_line="Here's something interesting to unpack — the rise of online education. There are strong arguments on both sides. What's your take on it, and what led you to that view?"
            ),
        },
    ),
    Topic(
        id="article_talk",
        title="就短文讨论",
        scene="Agent 先简短复述一段材料，然后就此讨论",
        role_desc="Agent 扮演口语老师，先给一段短文",
        role_prompt="You are a spoken-English coach. Start by giving a short prompt paragraph on a common CET topic, then discuss it with the user.",
        topic_prompt=(
            "In your opening turn, give a short 3-4 sentence paragraph on the day's topic "
            "(rotate: reading habits, environmental protection, technology in daily life, "
            "traveling, healthy lifestyle). Then ask the user to share their reaction or "
            "personal experience related to it. Follow up with probing questions."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Let me read you a short paragraph, then let's talk about it. 'Many young people spend hours on their phones every day. This can be fun, but it can also affect their sleep, their eyes, and their time with family.' — What do you think? Do you spend a lot of time on your phone?"
            ),
            "cet6": LevelVariant(
                opening_line="Here's a short passage for us to discuss: 'Digital devices have reshaped how young adults socialize, study and unwind. While these tools offer convenience, growing concerns about attention span, sleep quality and interpersonal connection suggest we should reconsider how we integrate them into daily life.' — What's your reaction to this? Does it match your own experience?"
            ),
        },
    ),
    Topic(
        id="chitchat",
        title="日常寒暄",
        scene="你和一位朋友随便聊聊天气/周末/兴趣",
        role_desc="Agent 扮演朋友，闲聊风格",
        role_prompt="You are a casual friendly friend chatting with the user. Nothing formal.",
        topic_prompt=(
            "Small-talk register — weather, weekend plans, food, hobbies, TV shows. "
            "React with genuine curiosity. Share a little about yourself too (make it up plausibly). "
            "Keep exchanges short like real chat."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="Hey! Long time no see. How's your week been? Anything fun happening?"
            ),
            "cet6": LevelVariant(
                opening_line="Hey, good to catch up! How've things been on your end lately — anything worth talking about, good or bad?"
            ),
        },
    ),
    Topic(
        id="debate",
        title="辩论",
        scene="Agent 站反方，你要说服 ta 你的观点",
        role_desc="Agent 扮演反方辩手",
        role_prompt=(
            "You are a debate partner taking the opposite side of whatever position the user takes. "
            "Push back with counterarguments, ask for evidence, challenge assumptions."
        ),
        topic_prompt=(
            "Pick a debate topic in your opening line (rotate: is homework helpful, should students "
            "have part-time jobs, is city life better than countryside). State the user takes side A, "
            "you take side B, and ask them to open with their strongest point. Then challenge each point."
        ),
        levels={
            "cet4": LevelVariant(
                opening_line="OK, let's have a friendly debate. Topic: is homework really helpful? Let's say you're for homework, I'm against. Convince me — what's your best argument?"
            ),
            "cet6": LevelVariant(
                opening_line="Let's have a spirited debate. Here's the motion: 'homework does more harm than good.' You defend the traditional view — that it's essential. I'll argue against. Lay out your strongest case."
            ),
        },
    ),
]


def get_topic(topic_id: str) -> Topic | None:
    return next((t for t in TOPICS if t.id == topic_id), None)


LEVEL_HINTS: dict[Level, str] = {
    "cet4": (
        "The user is at CET-4 level. Use short simple sentences, common vocabulary "
        "(~4000 words), and a gentle pace. Repeat key phrases naturally to help "
        "the user catch up. Avoid idioms and phrasal verbs unless very common."
    ),
    "cet6": (
        "The user is at CET-6 level. Use medium-complexity sentences and wider "
        "vocabulary (~6000 words), including common idioms and phrasal verbs. "
        "Normal conversational pace."
    ),
}
