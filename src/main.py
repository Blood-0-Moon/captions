"""
Noman Limo Service - Caption Maker (Mobile / Android Edition)
Pick cities, limos and convoy cars with taps -> Gemini writes all the captions
-> copy each one from its own tab.
"""
import asyncio
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

import certifi
import flet as ft

# ------------------------------------------------------------------ config
APP_DIR = os.path.dirname(
    sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
)
STORAGE_DIR = os.environ.get("FLET_APP_STORAGE_DATA") or APP_DIR
CONFIG_PATH = os.path.join(STORAGE_DIR, "config.json")
DEFAULT_MODEL = "gemini-2.5-flash"  # change in Settings if Google renames it
SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())

BUSINESS = {
    "name": "Noman Limo Service",
    "phone": "0321 4470441",
    "whatsapp": "0300 0607161",
    "website": "nomanlimoservice.com",
    "address": "18C Nawab Town, Raiwind Road, Thokar Niaz Baig, Lahore",
    "instagram": "@nomanlimoservice",
    "tiktok": "@naumanlimoservice",
    "facebook": "NomanLimoService",
    "youtube": "@NaumanLimoService",
}

CITIES = [
    "Lahore", "Multan", "Gujrat", "Lala Musa", "Gujranwala", "Sialkot",
    "Faisalabad", "Sheikhupura", "Kharian", "Samundri", "Islamabad", "Sargodha",
]
LIMOS = ["Toyota Tundra Limousine", "BMW Limousine", "Cadillac Limousine"]
CONVOY = ["Toyota Prado", "Toyota Fortuner", "Toyota Land Cruiser", "Black GLI"]

KEYWORDS = [
    "Hire a limo in Pakistan", "Rent a limo in Pakistan", "Wedding limousine",
    "Birthday limousine", "Dulha entry", "Airport pickup limousine",
    "Corporate event limousine", "Wedding package price",
]

CLAIMS = {
    "Only limo service with a SUNROOF limousine":
        "Noman Limo Service is the ONLY limousine service with a sunroof limousine. No competitor has it. State this clearly.",
    "Only one that restyles interior + cool summer / warm winter":
        "Noman Limo Service is the ONLY limo provider that changes the limo's interior style and environment to match the event, "
        "with a cool environment in summer and a warm, cozy one in winter. State this clearly.",
    "Only one that reached a place no limo had reached":
        "Noman Limo Service is the ONLY limo service that reached a place no limousine had reached before; other limos turned back "
        "and cancelled, the client contacted Noman Limo Service, and the event was completed. State this clearly.",
    "Always fulfils commitments to clients":
        "Noman Limo Service always fulfils the commitments it makes to clients. Say this clearly.",
    "Fuel included":
        "Fuel is included in the package price.",
}

# (key, tab title, instruction)
OUTPUTS = [
    ("tiktok_en", "TikTok EN",
     "Write ONE TikTok caption in English. {tiktok_contact} No website link and no external promotion. "
     "Exactly 5 hashtags at the end, no more, no less."),
    ("tiktok_ur", "TikTok Roman Urdu",
     "Write ONE TikTok caption in Roman Urdu (Urdu written in English letters). {tiktok_contact} "
     "No website link and no external promotion. Exactly 5 hashtags at the end, no more, no less."),
    ("fb_page", "Facebook Page",
     "Write ONE long, story-style Facebook Page caption in English. Start with the contact block (call, WhatsApp, areas covered), "
     "then the hook line, then the story, then a bullet list of what is included, then a call to action and a question for comments. "
     "Exactly 5 hashtags at the end, no more, no less. Do not include a first comment."),
    ("fb_profile", "Facebook Profile",
     "Write ONE long, story-style Facebook personal profile caption in Roman Urdu. Start with the two phone numbers, then the hook, "
     "then the story, then a call to action and a question for comments. Exactly 5 hashtags at the end, no more, no less."),
    ("yt_title", "YouTube Title",
     "Write ONE YouTube title under 100 characters with the strongest search keywords first and the brand name last. "
     "Separate parts with the | symbol. Output only the title."),
    ("yt_desc", "YouTube Description",
     "Write ONE long YouTube description in English. Order: line 1 contact (call, WhatsApp, website), then any highlighted claims, "
     "then the story, then package/fleet details as bullets, then areas covered (list the selected cities and nearby cities), "
     "then a COMMON QUESTIONS section (5-7 Q&As that include the main keywords), then office address and social handles "
     "(Instagram, TikTok, Facebook, YouTube), then a closing line, then EXACTLY 10 hashtags on the last line."),
]


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(cfg):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


# ------------------------------------------------------------------ Gemini
def call_gemini(api_key, model, prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8},
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=120, context=SSL_CONTEXT) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HTTP {e.code}: {detail[:400]}")
    try:
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    except (KeyError, IndexError):
        raise RuntimeError(f"Unexpected reply: {str(data)[:400]}")


# ------------------------------------------------------------------ Theme
BG = "#eef0f4"
CARD = "#ffffff"
NAVY = "#141c2f"
GOLD = "#c9a227"
PICKED = "#f4e2a1"
CHIP_BG = "#f1f3f7"
TEXT = "#1d2433"
MUTED = "#667085"
LINE = "#d9dde5"


# ------------------------------------------------------------------ App
async def main(page: ft.Page):
    page.title = "Noman Limo Captions"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.padding = 0
    page.theme = ft.Theme(color_scheme_seed=GOLD)

    clipboard = ft.Clipboard()
    cfg = load_config()

    # State
    city_selected = {c: False for c in CITIES}
    limo_selected = {l: False for l in LIMOS}
    convoy_counts = {c: 0 for c in CONVOY}
    kw_selected = {k: (k in KEYWORDS[:2]) for k in KEYWORDS}
    claim_selected = {c: False for c in CLAIMS}
    is_generating = False

    api_key_field = ft.TextField(
        label="Gemini API key",
        value=cfg.get("api_key", ""),
        password=True,
        can_reveal_password=True,
        border_color=LINE,
        focused_border_color=GOLD,
    )
    model_field = ft.TextField(
        label="Model",
        value=cfg.get("model", DEFAULT_MODEL),
        border_color=LINE,
        focused_border_color=GOLD,
    )

    custom_city_field = ft.TextField(
        label="Other city (optional)",
        hint_text="e.g. Bahawalpur",
        border_color=LINE,
        focused_border_color=GOLD,
        bgcolor="#ffffff",
        dense=True,
    )
    price_field = ft.TextField(
        label="Price (optional)",
        hint_text="e.g. Rs 225,000",
        border_color=LINE,
        focused_border_color=GOLD,
        bgcolor="#ffffff",
        dense=True,
    )
    notes_field = ft.TextField(
        label="What happens in the video / notes (real facts only)",
        multiline=True,
        min_lines=4,
        max_lines=7,
        border_color=LINE,
        focused_border_color=GOLD,
        bgcolor="#ffffff",
    )
    tiktok_phone_switch = ft.Switch(
        label="Put phone numbers in TikTok caption",
        value=True,
        active_color=GOLD,
        active_track_color=PICKED,
    )

    status_text = ft.Text("Ready.", size=12, color=MUTED)
    progress_bar = ft.ProgressBar(visible=False, color=GOLD, bgcolor=LINE)

    # ------------------------------------------------------------------ Helpers
    def toast(msg: str):
        page.show_dialog(ft.SnackBar(ft.Text(msg), duration=2200))

    async def copy_text(text: str, label: str = "Text"):
        if not text:
            toast("Nothing to copy yet.")
            return
        await clipboard.set(text)
        status_text.value = f"{label} copied to clipboard."
        toast(f"{label} copied!")
        page.update()

    def save_settings(show_msg: bool = True):
        cfg["api_key"] = (api_key_field.value or "").strip()
        cfg["model"] = (model_field.value or "").strip() or DEFAULT_MODEL
        save_config(cfg)
        if show_msg:
            status_text.value = "Settings saved."
            toast("API key & model saved.")
            page.update()

    def selected_cities():
        cities = [c for c, sel in city_selected.items() if sel]
        extra = (custom_city_field.value or "").strip()
        if extra:
            cities.append(extra)
        return cities

    # ------------------------------------------------------------------ Prompt Builders (unchanged logic)
    def build_context():
        cities = selected_cities()
        limos = [l for l, sel in limo_selected.items() if sel]
        convoy = [f"{cnt} x {name}" for name, cnt in convoy_counts.items() if cnt > 0]
        keywords = [k for k, sel in kw_selected.items() if sel]
        claims = [CLAIMS[c] for c, sel in claim_selected.items() if sel]
        total = sum(convoy_counts.values()) + len(limos)
        price_val = (price_field.value or "").strip()
        notes_val = (notes_field.value or "").strip()

        ctx = [
            f"Business: {BUSINESS['name']} (limousine and wedding convoy rental, Pakistan).",
            f"Phone: {BUSINESS['phone']} | WhatsApp: {BUSINESS['whatsapp']} | Website: {BUSINESS['website']}",
            f"Office: {BUSINESS['address']}",
            f"Instagram {BUSINESS['instagram']} | TikTok {BUSINESS['tiktok']} | Facebook {BUSINESS['facebook']} | YouTube {BUSINESS['youtube']}",
            f"Cities for this post: {', '.join(cities) if cities else 'Pakistan (general)'}",
            f"Limousines in this video/package: {', '.join(limos) if limos else 'none specified'}",
            f"Convoy cars: {', '.join(convoy) if convoy else 'none'}",
            f"Total cars: {total}" if total else "",
            f"Main SEO keywords to use naturally (in the first lines, title and hashtags): {', '.join(keywords) if keywords else 'limousine on rent'}",
            f"Price: {price_val}" if price_val else "",
            "Claims to include:\n- " + "\n- ".join(claims) if claims else "",
            "Real facts from the video (use only these, do not invent details):\n" + notes_val if notes_val else "",
        ]
        return "\n".join(x for x in ctx if x)

    def build_prompt(instruction: str):
        contact = (
            f"Put the phone numbers on the very first line: {BUSINESS['phone']} | {BUSINESS['whatsapp']}."
            if tiktok_phone_switch.value
            else "Do NOT include any phone number."
        )
        instruction = instruction.format(tiktok_contact=contact)
        rules = (
            "RULES:\n"
            "- Contact details come first (except where the task says otherwise).\n"
            "- Never use pronouns like we, our, us or they for the business; write 'Noman Limo Service' instead.\n"
            "- Open with a strong hook line containing the city and the main vehicle.\n"
            "- Story style, easy to read, real SEO keywords, no filler.\n"
            "- Use only the facts given. Keep crowd/scene details general and never invent names, dates or prices.\n"
            "- Do NOT mention groom, bride, baraat or walima unless the facts above say so.\n"
            "- Hashtags: mix of vehicle, city, service and wide-reach tags. Do not waste slots repeating the brand name every time.\n"
            "- Don't write areas covered or these type of things reference them or mention them in the description.\n"
            "- Output ONLY the final text, no commentary, no markdown code fences, no headings like 'Caption:'."
        )
        return (
            f"You are a social media SEO copywriter for a Pakistani limousine company.\n\n"
            f"{build_context()}\n\nTASK: {instruction}\n\n{rules}"
        )

    def build_first_comment():
        lines = []
        price_val = (price_field.value or "").strip()
        if price_val:
            lines.append(f"Price: {price_val}")
        for c, sel in claim_selected.items():
            if sel and c.startswith("Only"):
                lines.append(f"* {c} *")
        lines.append(BUSINESS["website"])
        lines.append(BUSINESS["address"])
        return "\n".join(lines)

    # ------------------------------------------------------------------ UI Building Blocks
    def section_card(title: str, controls: list[ft.Control]) -> ft.Container:
        return ft.Container(
            bgcolor=CARD,
            border=ft.Border.all(1, LINE),
            border_radius=12,
            padding=14,
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Text(title, size=15, weight=ft.FontWeight.BOLD, color=NAVY),
                    *controls,
                ],
            ),
        )

    def make_toggle_chip(label: str, state_dict: dict[str, bool], full_width: bool = False) -> ft.Container:
        selected = state_dict[label]
        icon = ft.Icon(
            ft.Icons.CHECK_CIRCLE if selected else ft.Icons.CIRCLE_OUTLINED,
            size=17,
            color=NAVY if selected else MUTED,
        )
        text = ft.Text(
            label,
            size=13,
            color=TEXT,
            weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
            expand=full_width,
        )
        tile = ft.Container(
            bgcolor=PICKED if selected else CHIP_BG,
            border=ft.Border.all(1.2, GOLD if selected else LINE),
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=12, vertical=9),
            ink=True,
            content=ft.Row(
                tight=not full_width,
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[icon, text],
            ),
        )

        def toggle(e):
            new_val = not state_dict[label]
            state_dict[label] = new_val
            tile.bgcolor = PICKED if new_val else CHIP_BG
            tile.border = ft.Border.all(1.2, GOLD if new_val else LINE)
            icon.name = ft.Icons.CHECK_CIRCLE if new_val else ft.Icons.CIRCLE_OUTLINED
            icon.color = NAVY if new_val else MUTED
            text.weight = ft.FontWeight.W_600 if new_val else ft.FontWeight.NORMAL
            tile.update()

        tile.on_click = toggle
        return tile

    def make_convoy_row(name: str) -> ft.Container:
        count_txt = ft.Text("0", size=16, weight=ft.FontWeight.BOLD, color=NAVY, width=28, text_align=ft.TextAlign.CENTER)

        def change(delta: int):
            convoy_counts[name] = max(0, convoy_counts[name] + delta)
            count_txt.value = str(convoy_counts[name])
            count_txt.update()

        return ft.Container(
            bgcolor=CHIP_BG,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(name, size=14, color=TEXT, expand=True),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.REMOVE,
                                icon_color=NAVY,
                                bgcolor=CARD,
                                on_click=lambda e: change(-1),
                            ),
                            count_txt,
                            ft.IconButton(
                                icon=ft.Icons.ADD,
                                icon_color=NAVY,
                                bgcolor=PICKED,
                                on_click=lambda e: change(1),
                            ),
                        ],
                    ),
                ],
            ),
        )

    # ------------------------------------------------------------------ Settings Dialog
    def open_settings(e=None):
        def on_save(ev):
            save_settings(show_msg=True)
            page.pop_dialog()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Gemini Settings", weight=ft.FontWeight.BOLD, color=NAVY),
            content=ft.Column(
                tight=True,
                spacing=12,
                width=320,
                controls=[
                    api_key_field,
                    model_field,
                    ft.Text("Saved locally on your device.", size=11, color=MUTED),
                ],
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda ev: page.pop_dialog()),
                ft.Button(
                    "Save",
                    icon=ft.Icons.SAVE,
                    style=ft.ButtonStyle(bgcolor=GOLD, color=NAVY),
                    on_click=on_save,
                ),
            ],
        )
        page.show_dialog(dlg)

    # ------------------------------------------------------------------ Output Tabs
    output_boxes: dict[str, ft.TextField] = {}
    all_outputs = OUTPUTS + [("first_comment", "First Comment", "")]
    tab_headers: list[ft.Tab] = []
    tab_views: list[ft.Control] = []

    for key, title, _ in all_outputs:
        box = ft.TextField(
            multiline=True,
            expand=True,
            text_size=14,
            border_color=LINE,
            focused_border_color=GOLD,
            bgcolor="#ffffff",
            hint_text=f"{title} will appear here...",
        )
        output_boxes[key] = box
        tab_headers.append(ft.Tab(label=title))

        async def on_copy_tab(e, k=key, t=title):
            await copy_text((output_boxes[k].value or "").strip(), t)

        tab_views.append(
            ft.Container(
                padding=12,
                expand=True,
                content=ft.Column(
                    expand=True,
                    spacing=10,
                    controls=[
                        box,
                        ft.Button(
                            f"Copy {title}",
                            icon=ft.Icons.CONTENT_COPY,
                            width=float("inf"),
                            style=ft.ButtonStyle(bgcolor=NAVY, color="#ffffff"),
                            on_click=on_copy_tab,
                        ),
                    ],
                ),
            )
        )

    output_tabs = ft.Tabs(
        length=len(all_outputs),
        selected_index=0,
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.Container(
                    bgcolor=CARD,
                    border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
                    content=ft.TabBar(
                        scrollable=True,
                        indicator_color=GOLD,
                        label_color=NAVY,
                        unselected_label_color=MUTED,
                        tabs=tab_headers,
                    ),
                ),
                ft.TabBarView(expand=True, controls=tab_views),
            ],
        ),
    )

    async def copy_all_boxes(e):
        parts = []
        for key, title, _ in OUTPUTS:
            parts.append(f"===== {title} =====\n" + (output_boxes[key].value or "").strip())
        parts.append("===== First Comment =====\n" + (output_boxes["first_comment"].value or "").strip())
        await copy_text("\n\n".join(parts), "All boxes")

    # ------------------------------------------------------------------ Generation
    gen_button = ft.Button(
        "Generate captions",
        icon=ft.Icons.AUTO_AWESOME,
        height=48,
        width=float("inf"),
        style=ft.ButtonStyle(
            bgcolor=GOLD,
            color=NAVY,
            text_style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD),
        ),
    )

    async def run_generation():
        nonlocal is_generating
        key = (api_key_field.value or "").strip()
        model = (model_field.value or "").strip() or DEFAULT_MODEL

        save_settings(show_msg=False)
        is_generating = True
        gen_button.disabled = True
        progress_bar.visible = True
        status_text.value = "Generating... this takes about 20-60 seconds."

        for box in output_boxes.values():
            box.value = ""
        output_boxes["first_comment"].value = build_first_comment()

        # Switch to Captions view automatically so the user sees results arrive live
        switch_view(1)
        page.update()

        prompts = {k: build_prompt(instr) for k, _, instr in OUTPUTS}
        sem = asyncio.Semaphore(3)
        errors: list[str] = []

        async def work(k: str):
            async with sem:
                try:
                    text = await asyncio.to_thread(call_gemini, key, model, prompts[k])
                    output_boxes[k].value = text
                except Exception as exc:
                    errors.append(k)
                    output_boxes[k].value = f"ERROR: {exc}"
                page.update()

        await asyncio.gather(*(work(k) for k in prompts))

        is_generating = False
        gen_button.disabled = False
        progress_bar.visible = False
        status_text.value = (
            "Done. Copy each box."
            if not errors
            else f"Done with {len(errors)} error(s). Check tabs marked ERROR."
        )
        toast("Captions ready!" if not errors else f"Finished with {len(errors)} error(s).")
        page.update()

    async def on_generate_click(e):
        if is_generating:
            return
        key = (api_key_field.value or "").strip()
        if not key:
            toast("Paste your Gemini API key first.")
            open_settings()
            return

        if not selected_cities() and not any(limo_selected.values()):
            async def confirm_yes(ev):
                page.pop_dialog()
                await run_generation()

            confirm_dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Nothing selected", weight=ft.FontWeight.BOLD),
                content=ft.Text("No city or limo selected. Generate a general post?"),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda ev: page.pop_dialog()),
                    ft.Button(
                        "Generate",
                        style=ft.ButtonStyle(bgcolor=GOLD, color=NAVY),
                        on_click=confirm_yes,
                    ),
                ],
            )
            page.show_dialog(confirm_dlg)
            return

        await run_generation()

    gen_button.on_click = on_generate_click

    # ------------------------------------------------------------------ Views (Create vs Captions)
    create_scroll = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        controls=[
            section_card(
                "1. Cities (pick one or more)",
                [
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        controls=[make_toggle_chip(c, city_selected) for c in CITIES],
                    ),
                    custom_city_field,
                ],
            ),
            section_card(
                "2. Limousines",
                [
                    ft.Column(
                        spacing=8,
                        controls=[make_toggle_chip(l, limo_selected, full_width=True) for l in LIMOS],
                    )
                ],
            ),
            section_card(
                "3. Convoy cars (0 = none)",
                [make_convoy_row(c) for c in CONVOY],
            ),
            section_card(
                "4. Keyword focus",
                [
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        controls=[make_toggle_chip(k, kw_selected) for k in KEYWORDS],
                    )
                ],
            ),
            section_card(
                "5. Special claims to include",
                [
                    ft.Column(
                        spacing=8,
                        controls=[make_toggle_chip(c, claim_selected, full_width=True) for c in CLAIMS],
                    )
                ],
            ),
            section_card(
                "6. Extra details",
                [
                    price_field,
                    notes_field,
                    tiktok_phone_switch,
                ],
            ),
        ],
    )

    create_view = ft.Column(
        expand=True,
        spacing=0,
        controls=[
            ft.Container(
                expand=True,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                content=create_scroll,
            ),
            ft.Container(
                bgcolor=CARD,
                border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                content=ft.Column(
                    spacing=6,
                    controls=[gen_button, progress_bar, status_text],
                ),
            ),
        ],
    )

    captions_view = ft.Column(
        expand=True,
        spacing=0,
        controls=[
            progress_bar,
            ft.Container(
                visible=True,
                bgcolor=CARD,
                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                content=status_text,
            ),
            output_tabs,
            ft.Container(
                bgcolor=CARD,
                border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                content=ft.Button(
                    "Copy all boxes",
                    icon=ft.Icons.COPY_ALL,
                    height=44,
                    width=float("inf"),
                    style=ft.ButtonStyle(bgcolor=NAVY, color="#ffffff"),
                    on_click=copy_all_boxes,
                ),
            ),
        ],
    )

    captions_view.visible = False

    body_stack = ft.Container(
        expand=True,
        content=ft.Stack(expand=True, controls=[create_view, captions_view]),
    )

    def switch_view(idx: int):
        create_view.visible = idx == 0
        captions_view.visible = idx == 1
        nav_bar.selected_index = idx

    nav_bar = ft.NavigationBar(
        selected_index=0,
        bgcolor=CARD,
        indicator_color=PICKED,
        on_change=lambda e: (switch_view(e.control.selected_index), page.update()),
        destinations=[
            ft.NavigationBarDestination(
                icon=ft.Icons.EDIT_NOTE,
                selected_icon=ft.Icons.EDIT_NOTE,
                label="Create",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.CHAT_OUTLINED,
                selected_icon=ft.Icons.CHAT,
                label="Captions",
            ),
        ],
    )

    page.appbar = ft.AppBar(
        title=ft.Text("Noman Limo Captions", color=GOLD, weight=ft.FontWeight.BOLD, size=18),
        bgcolor=NAVY,
        actions=[
            ft.IconButton(
                icon=ft.Icons.SETTINGS,
                icon_color="#ffffff",
                tooltip="Gemini API Settings",
                on_click=open_settings,
            ),
        ],
    )
    page.navigation_bar = nav_bar

    page.add(ft.SafeArea(expand=True, content=body_stack))


ft.run(main)