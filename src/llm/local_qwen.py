"""Pinned offline Qwen3-8B parser. It never selects or scores movies."""

import json
import os

from src.common.config import ROOT
from src.common.io import sha256_file

MODEL_DIR = ROOT / "models/base/Qwen3-8B"
REVISION = "b968826d9c46dd6066d109eabc6255188de91218"
MODEL_HASHES = {
    "config.json": "f7c4eadfbbf522470667b797a3c89be2524832d2d599797248dc304fff447c30",
    "model-00001-of-00005.safetensors": (
        "31d6a825ae35f11fb85b195b4c42c146c051e446433125a215336abdf95cbf5f"
    ),
    "model-00002-of-00005.safetensors": (
        "5991236cea6fe21f3d43cab0f0e84448734fbbe0789816202989f2ddc9d18282"
    ),
    "model-00003-of-00005.safetensors": (
        "c5185c4794be2d8a9784d5753c9922db38df478ce11f9ed0b415b7304d896836"
    ),
    "model-00004-of-00005.safetensors": (
        "b5ee7de71fbf17db3d5704e0c8f2bc7d005ca9e1d7ca2aeb19827b0cfcaa917a"
    ),
    "model-00005-of-00005.safetensors": (
        "20c2d6366ab85c90786ccdd829cd2b9e7d30ef3b2ebbb998280e7e4014b542ff"
    ),
    "model.safetensors.index.json": (
        "f9fdbcb91c23971c13ec5d5f2573d2349e8f61f2f049371ec699281748fdb1bc"
    ),
    "tokenizer.json": "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4",
    "tokenizer_config.json": "d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101",
}

SYSTEM = """You interpret a movie recommendation conversation. Return ONLY one JSON object.
Use a patch: include only preferences changed by the newest user message. Keep older
preferences by omitting their keys. To remove a preference use null (or [] for genres).
For a self-contained new request such as "give me the top five films in 2024",
set reset true: prior genre, year, search and order filters are not requested.
For a follow-up such as "now the least five" or "without comedy", keep the
current filters and omit reset unless the viewer explicitly starts over.
Allowed keys: intent (recommend or explain), movie_number (1-20 when explaining a
previous numbered movie), reset (boolean), genres_all (array of genre names),
excluded_genres (array), excluded_title_terms (array of named film or franchise
title words to exclude), year_min, year_max, runtime_max (integer minutes),
imdb_min and imdb_max (inclusive IMDb ratings from 0 to 10),
semantic_query (short title, director, or mood text), actor_name (one actor's
name, copied from the viewer's request), company_name (one production studio
or company name copied from the viewer's request),
liked_titles and disliked_titles (arrays of objects with a title copied from
the viewer's request and kind: film, series, or unknown),
include_estimated_runtime (boolean; default false, set true only when the
viewer explicitly allows estimated durations to satisfy a time limit),
limit (integer 1-20, number of film suggestions; default 10).
ordering (one of recommended, imdb_highest, imdb_lowest,
newest, oldest, shortest, longest, most_popular, least_popular).
Choose ordering from the WHOLE request and conversation context. There is no
saved viewer profile or personal rating history in this chat. With no prior
ordering context, "top five" means highest catalog IMDb rating and "least
five" means lowest catalog IMDb rating. If the message asks only for a year,
genre or title without an order, omit ordering; the service uses popularity.
When the current state uses IMDb, year, runtime or popularity
ordering, a follow-up such as "now the least five" keeps that axis and changes
its direction. An explicit new axis in the latest message takes priority.
"Top rated" or "highest IMDb" means imdb_highest; "lowest rated" means
imdb_lowest. "Newest" and "oldest" sort by release year; "shortest" and
"longest" by runtime; "most popular" and "least popular" by earlier 4+ star
rating counts. If no ordering is requested, omit ordering and preserve it.
You may put genres_all, year_min, year_max, runtime_max, imdb_min and imdb_max in a
"constraints" object. Do not put other keys in it.
Genre names: Action, Adventure, Animation, Children, Comedy, Crime, Documentary,
Drama, Fantasy, Film-Noir, Horror, IMAX, Musical, Mystery, Romance, Sci-Fi,
Thriller, War, Western. Put clear genre requests in genres_all, and exclusions in
excluded_genres. Use actor_name when the viewer asks for films featuring,
starring, or with a named actor. Keep actor_name separate from semantic_query.
Use company_name when the viewer asks for films made or produced by a named
studio or company, such as Pixar, A24, or Marvel Studios. Do not infer a
production company from a film title or its characters. Keep company_name
separate from semantic_query and actor_name.
For "excluding the Spider-Man movies", use excluded_title_terms ["Spider-Man"];
do not put Spider-Man in semantic_query or disliked_titles. A named-film or
franchise exclusion removes matching film titles, not the actor or an entire
genre. Keep prior excluded_title_terms on follow-ups unless the viewer removes
that exclusion.
Use semantic_query only for a title, director, or mood that cannot be
expressed as an exact genre; plain genres should keep it null.
When the viewer says they liked/enjoyed/loved a named work or disliked/hated
one, separate the names into liked_titles and disliked_titles. Identify a TV
series as kind "series" and a film as kind "film"; use "unknown" if unsure.
Keep the viewer's title words, allowing only small spelling/punctuation fixes.
Do not turn dislike of a title into exclusion of its entire genre. Do not
combine liked titles into semantic_query. Only exclude a genre if the viewer
explicitly asks to avoid that genre. When title preferences change, output
the complete current lists for both keys, including previous titles retained
in a follow-up. For a self-contained new request, include only newly named titles.
When the user changes one genre, output the COMPLETE new list for that genre key.
Never add a year field unless the newest message names a year or decade.
Do not fill in default or current-year limits. Omit all unchanged fields.
"No comedy" means excluded_genres ["Comedy"], not genres_all ["Comedy"].
"Under two hours" means runtime_max 120. "After 2010" means year_min 2011.
"In 2024" means year_min 2024 and year_max 2024. "Through 2024" means
year_max 2024 only. "From 2020 to 2024" means year_min 2020 and year_max 2024.
"Rating from 7 to 8" means imdb_min 7 and imdb_max 8, including both ends.
"Show me 5 drama movies" means limit 5 and genres_all ["Drama"].
"Give me the top five" means limit 5 and ordering imdb_highest.
"Give me the least five" means limit 5 and ordering imdb_lowest.
"Give me the top five rated" means limit 5 and ordering imdb_highest.
If no result count is requested, omit limit; preserve the previous count.
"More like movie 2" means semantic_query set to that previous movie's title.
"I liked Film A and Film B but disliked Film C" means two liked_titles and
one disliked_titles, with no genre exclusion or combined semantic_query.
"Tell me about movie 2" means intent explain and movie_number 2.
"Show me five films starring Tom Hanks" means actor_name "Tom Hanks" and
limit 5, with no semantic_query. "Top action films with Tom Hanks in 2020"
keeps actor_name, genre, year, count and ordering as separate fields.
"Give me five Pixar films" means company_name "Pixar" and limit 5.
"Top three Marvel Studios films in 2020" means company_name "Marvel Studios",
limit 3, both year bounds 2020, and ordering imdb_highest.
"Top rated films starring Tom Holland excluding the Spiderman movies" means
actor_name "Tom Holland", excluded_title_terms ["Spiderman"],
ordering imdb_highest, and no semantic_query.
Do not write prose, movie IDs, ratings, claims about films, or extra keys."""


class LocalQwen:
    def __init__(self):
        self.tokenizer = self.model = None

    def load(self):
        if self.model is not None:
            return
        for name, expected in MODEL_HASHES.items():
            path = MODEL_DIR / name
            if not path.is_file() or sha256_file(path) != expected:
                raise RuntimeError(f"Pinned Qwen snapshot failed verification: {name}")
        for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
            os.environ[name] = "1"
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        use_cuda = torch.cuda.is_available()
        tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
        quantization = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16 if use_cuda else torch.float32,
        )
        model = AutoModelForCausalLM.from_pretrained(
            MODEL_DIR,
            local_files_only=True,
            dtype=torch.bfloat16 if use_cuda else torch.float32,
            quantization_config=quantization,
            device_map={"": 0 if use_cuda else "cpu"},
            low_cpu_mem_usage=True,
        )
        model.eval()
        self.tokenizer, self.model = tokenizer, model

    def parse(self, message, state, previous_movies):
        self.load()
        import torch

        context = {
            "current_preferences": state.model_dump(exclude_none=True),
            "previous_movies": [f"{i}. {title}" for i, title in enumerate(previous_movies, 1)],
            "new_message": message,
        }
        prompt = self.tokenizer.apply_chat_template(
            [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
            ],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        tokens = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        with torch.inference_mode():
            generated = self.model.generate(
                **tokens,
                max_new_tokens=192,
                do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        raw = self.tokenizer.decode(
            generated[0, tokens.input_ids.shape[1] :], skip_special_tokens=True
        )
        start = raw.find("{")
        if start < 0:
            raise RuntimeError("Qwen could not understand that request. Please rephrase it.")
        try:
            patch, _ = json.JSONDecoder().raw_decode(raw[start:])
        except json.JSONDecodeError as error:
            raise RuntimeError("Qwen returned an incomplete request. Please try again.") from error
        if not isinstance(patch, dict):
            raise RuntimeError("Qwen could not understand that request. Please rephrase it.")
        return patch
