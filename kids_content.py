"""Trend signals and original, child-friendly Shorts scripts."""

from datetime import date
import re
from typing import TypedDict

from googleapiclient.discovery import build


class Scene(TypedDict):
    narration: str
    caption: str


class ShortStory(TypedDict):
    id: str
    topic: str
    title: str
    description: str
    tags: list[str]
    scenes: list[Scene]


TOPIC_TERMS = {
    "animals": ("animal", "animals", "pet", "puppy", "kitten", "ocean", "whale", "turtle"),
    "dinosaurs": ("dinosaur", "dino", "fossil", "prehistoric"),
    "food": ("food", "fruit", "snack", "recipe", "cooking"),
    "kindness": ("friend", "friendship", "kindness", "sharing", "family"),
    "learning": ("learn", "count", "number", "color", "shape", "letters"),
    "nature": ("garden", "flower", "plant", "bee", "weather", "rainbow"),
    "science": ("science", "experiment", "robot", "magnet", "bubble"),
    "space": ("space", "moon", "planet", "rocket", "star", "astronaut"),
    "weather": ("weather", "cloud", "rain", "snow", "storm"),
}

TOPIC_TAGS = {
    "animals": ("animals for kids", "animal story", "cute animal cartoon"),
    "dinosaurs": ("dinosaurs for kids", "dinosaur cartoon", "dino story"),
    "food": ("food for kids", "fruit story", "healthy snack"),
    "kindness": ("kindness for kids", "friendship story", "sharing for kids"),
    "learning": ("preschool learning", "shapes and numbers", "learning for kids"),
    "nature": ("nature for kids", "garden story", "plants for kids"),
    "science": ("science for kids", "simple science", "robot cartoon"),
    "space": ("space for kids", "moon and stars", "rocket cartoon"),
    "weather": ("weather for kids", "rainbow story", "cloud cartoon"),
}


def _story(
    story_id: str,
    topic: str,
    title: str,
    scenes: tuple[tuple[str, str], tuple[str, str], tuple[str, str]],
) -> ShortStory:
    topic_tag = topic.replace("_", " ").title()
    return {
        "id": story_id,
        "topic": topic,
        "title": f"{title} #Shorts",
        "description": (
            f"An original, gentle 3D cartoon for young children about {topic_tag.lower()}. "
            "#Kids #Cartoon #Shorts"
        ),
        "tags": [
            "kids cartoon",
            "3D animation for kids",
            "children's story",
            "preschool cartoon",
            *TOPIC_TAGS[topic],
            "YouTube Shorts",
        ],
        "scenes": [
            {"narration": narration, "caption": caption}
            for narration, caption in scenes
        ],
    }


STORY_BANK: tuple[ShortStory, ...] = (
    _story("moon-sticker", "space", "Pip's Moon Sticker", (
        ("Pip found a shiny moon sticker beside the toy rocket and wondered where the real moon went each morning.", "WHERE DOES THE MOON GO?"),
        ("Dot pointed to the bright blue sky. The moon was still there, just hiding in the sunshine.", "LOOK UP, PIP!"),
        ("They waved hello anyway. The moon can visit again tonight, right above their cozy little garden.", "SEE YOU TONIGHT, MOON!"),
    )),
    _story("traveling-seed", "nature", "The Traveling Seed", (
        ("A tiny seed tumbled from a flower and landed near Pip's colorful garden path.", "A TINY TRAVELER"),
        ("Dot helped tuck it into soft soil, then they gave it a little drink of water.", "WATER, SUN, AND TIME"),
        ("After many sunny days, a green sprout peeked out. The friends cheered for their new plant.", "HELLO, LITTLE SPROUT!"),
    )),
    _story("bubble-pop", "science", "The Bubble Surprise", (
        ("Pip blew one enormous bubble, and Dot watched the rainbow colors spin around its shiny surface.", "A RAINBOW BUBBLE!"),
        ("The bubble floated slowly past the flowers. Pip and Dot followed with gentle, careful steps.", "FLOAT, FLOAT, FLOAT"),
        ("It popped with a tiny plip. They laughed and tried again with a smaller bubble.", "PLIP! TRY AGAIN"),
    )),
    _story("turtle-helper", "animals", "Dot Helps a Turtle", (
        ("Dot met a little turtle beside a puddle. The turtle wanted to reach the sunny grass.", "A LITTLE DETOUR"),
        ("Pip moved a toy block out of the way, leaving a clear path for the turtle.", "MAKE A CLEAR PATH"),
        ("The turtle reached the grass at its own pace. Dot learned that slow is perfectly okay.", "SLOW IS OKAY"),
    )),
    _story("shape-picnic", "learning", "The Shape Picnic", (
        ("Pip packed round apples, square napkins, and a triangle-shaped kite for a picnic in the park.", "SHAPES EVERYWHERE"),
        ("Dot spotted circles on the plates and a rectangle on Pip's little lunchbox.", "CAN YOU SPOT ONE?"),
        ("They named each shape together, then enjoyed a happy snack under a shady tree.", "A SHAPE-FILLED DAY"),
    )),
    _story("cloud-surprise", "weather", "A Cloud's Rainy Surprise", (
        ("A fluffy cloud drifted above the garden while Pip and Dot planted tiny flower seeds.", "A FLUFFY CLOUD"),
        ("Soft raindrops tapped the leaves. The friends opened a bright umbrella and watched from below.", "TAP, TAP, TAP"),
        ("When the shower passed, the flowers sparkled. A rainbow stretched across the sunny sky.", "A RAINBOW APPEARS"),
    )),
    _story("dino-footprints", "dinosaurs", "Dino Counts Footprints", (
        ("Dino found three big footprints in the sand and called Pip over to have a look.", "ONE, TWO, THREE"),
        ("Together they counted each print, then made three tiny pretend footprints beside them.", "BIG PRINTS, SMALL PRINTS"),
        ("Dino smiled. Counting was more fun with a friend, so they counted all the way home.", "COUNT WITH A FRIEND"),
    )),
    _story("shared-crayon", "kindness", "One Crayon, Two Friends", (
        ("Dot wanted to draw a blue bird, but Pip was using the only blue crayon.", "ONE BLUE CRAYON"),
        ("Pip offered to take turns. Dot drew a wing while Pip colored the sky.", "TAKE TURNS"),
        ("Their picture became a bright bluebird flying over a sunny garden they made together.", "A PICTURE FOR TWO"),
    )),
    _story("fruit-picnic", "food", "The Rainbow Fruit Picnic", (
        ("Pip and Dot packed red berries, orange slices, yellow bananas, and green grapes for a picnic.", "A COLORFUL PICNIC"),
        ("They arranged the fruit in a rainbow and chose a new color to taste together.", "PICK A COLOR"),
        ("The friends enjoyed their snack outside and saved a little space for one more grape.", "YUMMY AND BRIGHT"),
    )),
    _story("shy-star", "space", "The Shy Little Star", (
        ("A little star felt shy behind a cloud while Pip and Dot watched the evening sky.", "A SHY LITTLE STAR"),
        ("Pip and Dot shared a quiet wave. The star peeked out and gave a gentle twinkle.", "A FRIENDLY WAVE"),
        ("Soon more stars appeared. The whole sky glowed, and the little star did not feel alone.", "YOU ARE NOT ALONE"),
    )),
    _story("octopus-hats", "animals", "The Octopus's Eight Hats", (
        ("An octopus found eight silly hats at the beach and wondered how many arms could wear them.", "EIGHT SILLY HATS"),
        ("Pip counted each arm while Dot placed one soft hat nearby at a time.", "COUNT EACH ARM"),
        ("The octopus picked a favorite hat and gave the others back for everyone to share.", "SHARE THE FUN"),
    )),
    _story("busy-bee", "nature", "The Bee's Garden", (
        ("A busy bee buzzed past Pip's garden and stopped near a flower with bright yellow petals.", "BUZZ TO THE FLOWER"),
        ("Dot watched from a safe distance as the bee visited flowers, one after another.", "WATCH FROM A DISTANCE"),
        ("The garden looked cheerful and full. Pip and Dot thanked the tiny visitor with a wave.", "THANK YOU, LITTLE BEE"),
    )),
    _story("magnet-dance", "science", "The Magnet's Little Dance", (
        ("Pip held a toy magnet near a paperclip and watched the paperclip slide closer.", "COME CLOSER"),
        ("Dot tried a wooden block. It stayed put, so they tested another safe toy together.", "LET'S TEST ANOTHER"),
        ("They learned that some materials are magnetic and some are not. Science can be a playful question.", "ASK, TEST, DISCOVER"),
    )),
    _story("firefly-count", "learning", "Count the Fireflies", (
        ("At dusk, Pip and Dot spotted one gentle glow, then two more near the garden fence.", "ONE, TWO, THREE"),
        ("They counted the fireflies as they blinked softly above the flowers.", "COUNT THE GLOWING DOTS"),
        ("The friends watched quietly, then headed inside when it was time for bed.", "GOOD NIGHT, FIREFLIES"),
    )),
    _story("dino-nest", "dinosaurs", "Dino's Gentle Nest", (
        ("Dino found a tiny bird nest on a low branch and stopped before getting too close.", "A TINY NEST"),
        ("Pip reminded Dino to watch quietly and give the little family plenty of room.", "WATCH FROM FAR AWAY"),
        ("They walked along the path instead. Being gentle can help animals feel safe.", "GENTLE IS KIND"),
    )),
    _story("teamwork-tower", "kindness", "The Teamwork Tower", (
        ("Pip stacked three blocks, but the tower wobbled whenever Dot added another one.", "A WOBBLY TOWER"),
        ("They tried a wide block at the bottom and took turns placing each piece carefully.", "BUILD TOGETHER"),
        ("The tower stood tall. Pip and Dot celebrated their teamwork with a happy little dance.", "TEAMWORK BUILDS BIG"),
    )),
    _story("patient-rocket", "space", "The Patient Rocket", (
        ("Pip's pretend rocket was ready, but Dot was still fastening a paper star to its side.", "READY FOR LAUNCH?"),
        ("Pip waited and helped Dot press the star gently into place.", "WAITING CAN HELP"),
        ("They counted down together and sent the toy rocket soaring across their cozy playroom.", "THREE, TWO, ONE!"),
    )),
    _story("snowflake-shape", "weather", "The Snowflake's Shape", (
        ("A paper snowflake drifted past Pip's window, with six little points around its center.", "SIX LITTLE POINTS"),
        ("Dot made another from paper, folding slowly and asking a grown-up to help with scissors.", "ASK A GROWN-UP"),
        ("Their snowflakes looked different, but both were lovely decorations for a chilly day.", "EVERY SHAPE IS SPECIAL"),
    )),
    _story("puddle-puppy", "animals", "The Puppy and the Puddle", (
        ("A puppy saw a puddle on the path and paused to look at the clouds reflected inside.", "A MIRROR PUDDLE"),
        ("Pip found a dry path around it, and Dot called the puppy over with a friendly wave.", "THIS WAY, FRIEND"),
        ("The puppy trotted safely past. The clouds floated on in the puddle's tiny sky.", "A SKY ON THE GROUND"),
    )),
    _story("sunflower-turn", "nature", "The Sunflower Turns", (
        ("Pip and Dot noticed a sunflower leaning toward a bright patch of morning sunlight.", "FOLLOW THE SUN"),
        ("They watched from the garden path and saw the tall flower moving gently as it grew.", "GROW A LITTLE EACH DAY"),
        ("The sunflower stood bright and tall. Pip drew a picture to remember the sunny morning.", "A SUNNY MEMORY"),
    )),
    _story("carrot-parade", "food", "Carrot's Color Parade", (
        ("A bright orange carrot rolled beside a red tomato and a green cucumber on the picnic blanket.", "A COLOR PARADE"),
        ("Dot sorted the vegetables by color while Pip set out clean plates for snack time.", "SORT BY COLOR"),
        ("They washed their hands, asked a grown-up, and enjoyed a crunchy garden snack together.", "WASH, THEN SNACK"),
    )),
    _story("recycling-robot", "science", "The Recycling Robot", (
        ("Pip's toy robot found a clean paper box and wondered whether it could become something new.", "WHAT CAN THIS BECOME?"),
        ("With a grown-up's help, they sorted clean paper and cardboard into the right recycling bin.", "SORT WITH A GROWN-UP"),
        ("The box became a pretend rocket for playtime. Reusing things can spark new ideas.", "A BOX CAN FLY"),
    )),
    _story("missing-number", "learning", "The Missing Number", (
        ("Pip counted one, two, then paused. Which number comes next in the little block tower?", "WHAT COMES NEXT?"),
        ("Dot placed a third block on top and counted each one slowly with Pip.", "ONE, TWO, THREE"),
        ("They finished the tower and clapped. Practicing together made the number easier to remember.", "PRACTICE TOGETHER"),
    )),
    _story("friendly-wave", "kindness", "A Friendly Wave", (
        ("Dot saw a new neighbor watching the playground from the path and gave a gentle wave.", "A FRIENDLY HELLO"),
        ("Pip asked if the neighbor wanted to join their block game, then waited for an answer.", "ASK, THEN WAIT"),
        ("The neighbor smiled and joined in. A kind invitation can help someone feel welcome.", "YOU ARE WELCOME HERE"),
    )),
    _story("gentle-dino", "dinosaurs", "Dino's Gentle Steps", (
        ("Dino loved stomping, but a tiny toy village was right beside the path.", "LOOK BEFORE YOU STOMP"),
        ("Pip showed Dino a wide, empty place where big pretend footsteps had plenty of room.", "FIND A SAFE SPACE"),
        ("Dino stomped there softly, then helped rebuild the little block village with Dot.", "PLAY GENTLY"),
    )),
    _story("planet-ring", "space", "The Planet's Ring", (
        ("Pip spun a soft toy ball while Dot slipped a paper ring around it for a pretend planet.", "A PLANET WITH A RING"),
        ("They watched the ring circle the ball and imagined a tiny spaceship nearby.", "ROUND AND ROUND"),
        ("Their toy planet sailed across the playroom. Then they carefully put every piece away.", "MISSION COMPLETE"),
    )),
    _story("raindrop-garden", "weather", "The Little Raindrop", (
        ("A raindrop slid down a leaf and landed beside a thirsty flower in the garden.", "A LITTLE DROP"),
        ("Pip and Dot watched more gentle rain fall while they stayed cozy under the porch.", "WATCH FROM SHELTER"),
        ("Later, the flower looked fresh and bright. Rain helps many plants grow.", "THANK YOU, RAIN"),
    )),
    _story("whale-bubble", "animals", "The Whale's Big Bubble", (
        ("A friendly whale made a round bubble that floated slowly through the blue ocean.", "A BUBBLE IN THE SEA"),
        ("Dot watched it shimmer while Pip counted three tiny fish swimming safely nearby.", "COUNT THE FISH"),
        ("The bubble rose and popped at the surface. The whale waved its tail and swam on.", "OFF IT GOES"),
    )),
)


def discover_trend_scores(api_key: str, region_code: str = "US") -> dict[str, float]:
    """Rank kid-friendly story topics using public popular-video metadata only."""
    youtube = build("youtube", "v3", developerKey=api_key, cache_discovery=False)
    scores = {topic: 0.0 for topic in TOPIC_TERMS}
    popular_videos = []

    for category_id in ("1", "15", "24", "27"):
        response = youtube.videos().list(
            part="snippet,contentDetails",
            chart="mostPopular",
            regionCode=region_code,
            videoCategoryId=category_id,
            maxResults=50,
        ).execute()
        popular_videos.extend(response.get("items", []))

    if not popular_videos:
        raise RuntimeError(
            f"YouTube returned no popular videos for region {region_code}."
        )

    short_videos = [
        item
        for item in popular_videos
        if _duration_seconds(item.get("contentDetails", {}).get("duration", "")) <= 180
    ]
    videos = short_videos or popular_videos
    if not short_videos:
        print(
            "The public chart returned no videos up to three minutes; "
            "using broad popular-video metadata for topic signals."
        )

    for rank, item in enumerate(videos):
        snippet = item.get("snippet", {})
        text = " ".join(
            [snippet.get("title", ""), *snippet.get("tags", [])]
        ).casefold()
        weight = 1.0 / (rank + 1)
        for topic, terms in TOPIC_TERMS.items():
            if any(
                re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text)
                for term in terms
            ):
                scores[topic] += weight

    leaders = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:3]
    print(
        f"Scanned public trend metadata for {len(videos)} videos; "
        f"leading broad topics: {', '.join(topic for topic, _ in leaders)}"
    )
    return scores


def _duration_seconds(duration: str) -> float:
    match = re.fullmatch(
        r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?",
        duration,
    )
    if not match:
        return float("inf")
    hours, minutes, seconds = match.groups()
    return int(hours or 0) * 3600 + int(minutes or 0) * 60 + float(seconds or 0)


def select_daily_story(
    trend_scores: dict[str, float],
    local_date: date,
    slot_index: int,
) -> ShortStory:
    if not 0 <= slot_index < 4:
        raise ValueError("slot_index must be between 0 and 3")

    slot_stories = [
        story
        for index, story in enumerate(STORY_BANK)
        if index % 4 == slot_index
    ]
    ranked = sorted(
        slot_stories,
        key=lambda story: (-trend_scores.get(story["topic"], 0.0), story["id"]),
    )
    story_index = local_date.toordinal() % len(ranked)
    return ranked[story_index]
