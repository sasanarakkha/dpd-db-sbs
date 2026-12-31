import re
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, cast

import flet as ft

from gui2.dpd_fields_examples import DpdExampleField, book_codes
from gui2.dpd_fields_classes import DpdTextField
from tools.example_cleaning import clean_example
from gui2.dps_example_stash_manager import DpsExampleStashManager
from gui2.toolkit import ToolKit
from gui2.ui_utils import compact_button_style, field_border, request_focus
from tools.cst_source import (
    CstSourceSuttaExample,
)
from tools.speech_marks import SpeechMarkManager
from tools.tsv_read_write import read_tsv_dict
from difflib import SequenceMatcher

if TYPE_CHECKING:
    from gui2.dps_view import DpsView
    from gui2.example_stash_manager import ExampleStashManager

# The base class types its handlers with the general ControlEvent, which no control
# accepts as its own event type
Handler = Callable[..., Any]


class DpsExampleField(DpdExampleField):
    def __init__(
        self,
        ui,
        field_name: str,
        dps_fields,
        toolkit: ToolKit,
        stash_manager=None,
        on_focus=None,
        on_change=None,
        on_submit=None,
        on_blur=None,
        simple_mode: bool = False,
    ):
        self.ui = ui
        self.field_name = field_name
        self.dps_fields = dps_fields

        self.toolkit: ToolKit = toolkit

        self.speech_marks_manager: SpeechMarkManager = self.toolkit.speech_marks_manager
        self.speech_marks_dict = self.speech_marks_manager.get_speech_marks()

        self.simple_mode = simple_mode
        # Use passed stash manager or create new one if not provided. DPS supplies its
        # own stash-manager type; cast to the base attribute type so the intentional
        # override type-checks, and read it back through `_stash` for DPS-typed access.
        self.stash_manager = cast(
            "ExampleStashManager",
            stash_manager
            or DpsExampleStashManager(
                self.ui.toolkit, self._view.dpspth.example_stash_json_path
            ),
        )
        # Initialize archive index as instance variable
        self.archived_example_index = 0
        ft.Column.__init__(self, expand=True)

        self.text_field = DpdTextField(
            name=field_name,
            multiline=True,
            on_focus=self.update_counter,
            on_change=self.clean_text,
            on_submit=on_submit,
            on_blur=on_blur,
        )

        # --- Controls for Toggle Visibility ---
        if not self.simple_mode:
            self.bold_field = ft.TextField(
                "",
                border=field_border(),
                width=240,
                label="bold",
                label_style=ft.TextStyle(color=ft.Colors.GREY_700, size=15),
                expand=True,
                dense=True,
                text_size=15,
                # keeps the focus here on Enter, see gui2/dpd_fields_examples.py
                shift_enter=True,
                max_lines=1,
                on_submit=cast(Handler, self.click_bold_example),
                on_blur=cast(Handler, self._handle_last_control_blur),
            )
            self.counter_field = ft.Text(
                "",
                size=15,
                width=40,
                expand=False,
            )

            self.book_options = [
                ft.dropdown.Option(key=item, text=item) for item in book_codes
            ]

            self.book_dropdown = ft.Dropdown(
                options=self.book_options,
                width=300,
                text_size=17,
                label="book",
                label_style=ft.TextStyle(color=ft.Colors.GREY_700, size=15),
                editable=True,
                enable_filter=True,
                border=field_border(color=ft.Colors.GREY_800),
                on_blur=cast(Handler, self._handle_book_blur),
            )

            self.word_to_find_field = ft.TextField(
                "",
                width=300,
                label="word to find",
                label_style=ft.TextStyle(color=ft.Colors.GREY_700, size=15),
                on_submit=cast(Handler, self._click_search_dialog_ok),
                border=field_border(),
            )

            # Toggle Button
            self._toggle_tools_button = ft.IconButton(
                icon=ft.Icons.VISIBILITY_OFF_OUTLINED,
                tooltip="Show Tools",
                on_click=cast(Handler, self._toggle_tools_visibility),
                icon_color=ft.Colors.BLUE_GREY_300,
            )

            # Search row (initially hidden)
            self._search_row = ft.Row(
                [
                    self.book_dropdown,
                    self.word_to_find_field,
                ],
                spacing=0,
                visible=False,
                wrap=True,
            )

            # Action buttons row (initially hidden)
            self._actions_row = ft.Row(
                [
                    ft.Button(
                        "Clean",
                        on_click=cast(Handler, self.click_clean_example),
                        style=compact_button_style(),
                    ),
                    ft.Button(
                        "Delete",
                        on_click=cast(Handler, self.click_delete_example),
                        style=compact_button_style(),
                    ),
                    ft.Button(
                        "Swap",
                        on_click=cast(Handler, self.click_swap_example),
                        style=compact_button_style(),
                    ),
                    ft.Button(
                        "Stash",
                        on_click=cast(Handler, self._click_stash_example),
                        style=compact_button_style(),
                    ),
                    ft.Button(
                        "Reload",
                        on_click=cast(Handler, self._click_reload_example),
                        style=compact_button_style(),
                    ),
                    ft.Button(
                        "Last",
                        on_click=cast(Handler, self._click_last_example),
                        style=compact_button_style(),
                    ),
                    ft.Button(
                        "Arch",
                        on_click=cast(Handler, self._click_arch_example),
                        style=compact_button_style(),
                    ),
                ],
                spacing=0,
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                visible=False,
                wrap=True,
            )

        self.controls = []
        # Add toggle button and hidden rows if not in simple mode
        if not self.simple_mode:
            self.controls.append(ft.Row([self._toggle_tools_button]))
            self.controls.append(self._search_row)
            self.controls.append(self._actions_row)

        self.controls.append(
            self.text_field,
        )
        if not self.simple_mode:
            self.controls.append(
                ft.Row([self.bold_field, self.counter_field], spacing=5)
            )

        self.spacing = 0
        self.cst_examples: list[CstSourceSuttaExample] = []
        self.example_index: str = ""

    @property
    def _stash(self) -> "DpsExampleStashManager":
        """DPS-typed view of the stash manager stored in the base attribute."""
        return cast("DpsExampleStashManager", self.stash_manager)

    @property
    def _view(self) -> "DpsView":
        """DPS-typed view of the base `ui` attribute."""
        return cast("DpsView", self.ui)

    @property
    def _active_page(self) -> ft.Page:
        """Non-optional page handle (base exposes `page` as `Page | None`)."""
        return self.page

    def _handle_last_control_blur(self, e: ft.ControlEvent):
        """Hides the tools if they are visible when the last control loses focus.
        Also adds apostrophes, hyphenations and saves current example"""

        if self._search_row.visible:
            # Base handler ignores `e`; pass a typed None for the programmatic toggle.
            self._toggle_tools_visibility(cast(ft.ControlEvent, None))

        fields_dict = self.get_fields_dps()

        # Save current example to stash
        example_field = fields_dict.get("example")
        if example_field and hasattr(example_field, "value") and example_field.value:
            # Create dictionary with field values
            stash_dict: dict[str, str] = {}
            for field_name, field in fields_dict.items():
                if field and hasattr(field, "value") and field.value:
                    stash_dict[field_name] = field.value

            if stash_dict:
                self._stash.last_example = stash_dict

        # handle hyphenations and apostrophes
        if (
            example_field
            and hasattr(example_field, "value")
            and example_field.value
            and ("'" in example_field.value or "-" in example_field.value)
        ):
            self._handle_hyphens_and_apostrophes(example_field.value)

    def get_fields_dps(self) -> dict[str, ft.TextField | None]:
        """Return all relevant fields for the current example field as a dictionary.

        Named distinctly from the base ``get_fields`` (which returns a source/sutta/
        example tuple): DPS overrides every base caller, so this DPS-only dict contract
        never has to satisfy the base method's signature.
        """
        # Extract example type and index from field name
        # e.g., "dps_sbs_example_1" -> type="sbs", index="1"
        # e.g., "dps_dhp_example" -> type="dhp", index=None
        # e.g., "dps_example_1" -> type="dpd", index="1"
        parts = self.field_name.split("_")

        # Handle different field name structures
        if len(parts) == 4:
            # 4-part field names: "dps_sbs_example_1", "dps_sbs_example_2"
            example_type = parts[1]  # "sbs"
            index = parts[3]  # "1" or "2"
        elif len(parts) == 3:
            # 3-part field names: "dps_dhp_example", "dps_pat_example", etc.
            example_type = parts[1]  # "dhp", "pat", "vib", etc.
            index = None  # No index for single examples

            # Special case for DPD examples: "dps_example_1", "dps_example_2"
            if example_type == "example" and parts[2] in ["1", "2"]:
                example_type = "dpd"
                index = parts[2]  # "1" or "2"
        else:
            # Fallback for unexpected field names
            example_type = "sbs"  # default
            index = "1"  # default

        fields_dict: dict[str, ft.TextField | None] = {}

        # Construct field names based on type and index
        if index:
            # Indexed examples (SBS examples 1 and 2, DPD examples 1 and 2)
            # Special handling for DPD examples - they use different field naming convention
            if example_type == "dpd":
                source_field_name = f"dps_source_{index}"
                sutta_field_name = f"dps_sutta_{index}"
            else:
                source_field_name = f"dps_{example_type}_source_{index}"
                sutta_field_name = f"dps_{example_type}_sutta_{index}"

            # Add SBS-specific fields for SBS examples
            if example_type == "sbs":
                fields_dict["chant_pali"] = self.dps_fields.fields.get(
                    f"dps_sbs_chant_pali_{index}"
                )
                fields_dict["chant_eng"] = self.dps_fields.fields.get(
                    f"dps_sbs_chant_eng_{index}"
                )
                fields_dict["chapter"] = self.dps_fields.fields.get(
                    f"dps_sbs_chapter_{index}"
                )
        else:
            # Non-indexed examples (DHP, PAT, VIB, CLASS, DISCOURSES)
            source_field_name = f"dps_{example_type}_source"
            sutta_field_name = f"dps_{example_type}_sutta"

            # Add class-specific field for class examples
            if example_type == "class":
                fields_dict["translation"] = self.dps_fields.fields.get(
                    "dps_class_example_translation"
                )
                fields_dict["extra"] = self.dps_fields.fields.get("dps_class_extra")
                fields_dict["anki"] = self.dps_fields.fields.get("dps_class_anki")

        # Add core fields
        fields_dict["source"] = self.dps_fields.fields.get(source_field_name)
        fields_dict["sutta"] = self.dps_fields.fields.get(sutta_field_name)
        fields_dict["example"] = self.dps_fields.fields.get(self.field_name)

        return fields_dict

    def choose_example(self) -> None:
        """Open the dialog with nothing chosen, not the number of the last search."""
        self.example_index = ""
        super().choose_example()

    def click_choose_example_ok(self, e: ft.ControlEvent):
        if not self.example_index:
            return

        self.choose_example_dialog.open = False
        self._active_page.update()

        # add back into page
        cst_example = self.cst_examples[int(self.example_index)]
        fields_dict = self.get_fields_dps()

        source_field = fields_dict.get("source")
        sutta_field = fields_dict.get("sutta")
        example_field = fields_dict.get("example")

        if source_field:
            source_field.value = cst_example.source
        if sutta_field:
            sutta_field.value = cst_example.sutta
        if example_field:
            example_field.value = clean_example(
                cst_example.example, self.speech_marks_manager
            )

        # Automatically populate word_to_find_field with stem (Pass2Add style)
        searched_word = self.word_to_find_field.value
        if (
            searched_word and len(searched_word) > 1
        ):  # Ensure word has at least 2 characters
            stem = searched_word[
                :-1
            ]  # Remove last character - exact same logic as Pass2Add
            self.word_to_find_field.value = stem
            self.word_to_find_field.update()  # Force immediate UI update
            request_focus(
                self.word_to_find_field
            )  # Focus on the field for quick editing

        self._active_page.update()

    def click_clean_example(self, e: ft.ControlEvent):
        if self.value:
            self.value = self.value.replace("<b>", "").replace("</b>", "")
            self.update()

    def click_swap_example(self, e: ft.ControlEvent):
        # For DPS, we'll implement swap between sbs_example_1 and sbs_example_2
        # and between dps_example_1 and dps_example_2
        if "sbs_example_1" in self.field_name:
            self._swap_examples("sbs", "1", "2")
        elif "sbs_example_2" in self.field_name:
            self._swap_examples("sbs", "2", "1")
        elif "dps_example_1" in self.field_name:
            self._swap_examples("dpd", "1", "2")
        elif "dps_example_2" in self.field_name:
            self._swap_examples("dpd", "2", "1")
        # Add similar logic for other example types if needed

    def _swap_examples(self, example_type: str, from_index: str, to_index: str):
        """Swap examples between two indices of the same type"""
        source_from = self.dps_fields.fields.get(
            f"dps_{example_type}_source_{from_index}"
        )
        sutta_from = self.dps_fields.fields.get(
            f"dps_{example_type}_sutta_{from_index}"
        )
        example_from = self.dps_fields.fields.get(
            f"dps_{example_type}_example_{from_index}"
        )

        source_to = self.dps_fields.fields.get(f"dps_{example_type}_source_{to_index}")
        sutta_to = self.dps_fields.fields.get(f"dps_{example_type}_sutta_{to_index}")
        example_to = self.dps_fields.fields.get(
            f"dps_{example_type}_example_{to_index}"
        )

        # Check if all fields exist and have value attribute
        if (
            source_from
            and source_to
            and sutta_from
            and sutta_to
            and example_from
            and example_to
            and hasattr(source_from, "value")
            and hasattr(source_to, "value")
            and hasattr(sutta_from, "value")
            and hasattr(sutta_to, "value")
            and hasattr(example_from, "value")
            and hasattr(example_to, "value")
        ):
            # Swap values
            source_x = source_from.value
            sutta_x = sutta_from.value
            example_x = example_from.value

            source_from.value = source_to.value
            sutta_from.value = sutta_to.value
            example_from.value = example_to.value

            source_to.value = source_x
            sutta_to.value = sutta_x
            example_to.value = example_x

            self._active_page.update()

    def click_delete_example(self, e: ft.ControlEvent):
        fields_dict = self.get_fields_dps()

        # Clear all fields in the dictionary
        for field in fields_dict.values():
            if field:
                field.value = ""

        # For SBS examples, also clear the additional chant and chapter fields
        parts = self.field_name.split("_")
        if len(parts) == 4 and parts[1] == "sbs":
            # This is an SBS example field like "dps_sbs_example_1" or "dps_sbs_example_2"
            index = parts[3]  # "1" or "2"

            # Clear chant and chapter fields
            chant_pali_field = self.dps_fields.fields.get(f"dps_sbs_chant_pali_{index}")
            chant_eng_field = self.dps_fields.fields.get(f"dps_sbs_chant_eng_{index}")
            chapter_field = self.dps_fields.fields.get(f"dps_sbs_chapter_{index}")

            if chant_pali_field:
                chant_pali_field.value = ""
            if chant_eng_field:
                chant_eng_field.value = ""
            if chapter_field:
                chapter_field.value = ""

        self._active_page.update()

    def _click_stash_example(self, e: ft.ControlEvent):
        """Stashes all relevant fields for the current example."""
        fields_dict = self.get_fields_dps()

        # Create dictionary with field values
        stash_dict: dict[str, str] = {}
        for field_name, field in fields_dict.items():
            if field and field.value:
                stash_dict[field_name] = field.value

        if stash_dict:
            self._stash.stash_shared_example(stash_dict)
            self.ui.update_message("Stashed current example data")
        else:
            self.ui.update_message("No data to stash")

    def _load_stashed(self, stashed: dict[str, str]) -> None:
        """Fill the fields from the stash. When it brings another sentence, the fields
        missing in it are cleared: they belong to the sentence before."""
        fields_dict = self.get_fields_dps()
        example_field = fields_dict.get("example")
        # the stash holds the sentence without bold
        current = example_field.value if example_field else ""
        old = re.sub(r"</?b>", "", current or "").strip()
        new = re.sub(r"</?b>", "", stashed.get("example", "")).strip()
        other_sentence = bool(old and "example" in stashed and old != new)

        for field_name, field in fields_dict.items():
            if field and (field_name in stashed or other_sentence):
                field.value = stashed.get(field_name, "")

    def _click_reload_example(self, e: ft.ControlEvent):
        """Reloads stashed data into all relevant fields."""
        stashed_data = self._stash.reload_shared_example()
        if stashed_data:
            self._load_stashed(stashed_data)
            self._active_page.update()
            self.ui.update_message("Reloaded stashed example data")
        else:
            self.ui.update_message("No stashed data found")

    def _click_last_example(self, e: ft.ControlEvent):
        """Loads the last saved example from stash."""
        if last_example := self._stash.last_example:
            self._load_stashed(last_example)
            self._active_page.update()

    def _click_arch_example(self, e: ft.ControlEvent):
        """Loads an example from the archive."""
        current_id = self._view.headword.id if self._view.headword else ""
        if not current_id:
            self.ui.update_message("No headword loaded")
            return

        ex_1 = self.dps_fields.fields["dps_sbs_example_1"].value
        ex_2 = self.dps_fields.fields["dps_sbs_example_2"].value
        ex_3 = self.dps_fields.fields["dps_dhp_example"].value
        ex_4 = self.dps_fields.fields["dps_pat_example"].value
        ex_5 = self.dps_fields.fields["dps_vib_example"].value
        ex_6 = self.dps_fields.fields["dps_class_example"].value
        ex_7 = self.dps_fields.fields["dps_discourses_example"].value

        new_index = self._handle_archive_example(
            current_id,
            ex_1,
            ex_2,
            ex_3,
            ex_4,
            ex_5,
            ex_6,
            ex_7,
            self.archived_example_index,
        )

        self.archived_example_index = new_index
        self._active_page.update()

    def paragraphs_are_similar_sbs(self, paragraph1, paragraph2, threshold):
        """Check if two paragraphs are similar based on a similarity threshold."""
        matcher = SequenceMatcher(None, paragraph1, paragraph2)
        return matcher.ratio() >= threshold

    def _handle_archive_example(
        self, current_id, ex_1, ex_2, ex_3, ex_4, ex_5, ex_6, ex_7, index
    ):
        """Handle archive example logic."""
        word_data = read_tsv_dict(self._view.dpspth.sbs_archive)
        input_examples = {ex_1, ex_2, ex_3, ex_4, ex_5, ex_6, ex_7}
        total_examples = 4  # Check all 4 examples from archive

        for row in word_data:
            if row.get("id") == str(current_id):
                sbs_examples = [
                    row.get("sbs_example_1"),
                    row.get("sbs_example_2"),
                    row.get("sbs_example_3"),
                    row.get("sbs_example_4"),
                ]

                sbs_sources = [
                    row.get("sbs_source_1", ""),
                    row.get("sbs_source_2", ""),
                    row.get("sbs_source_3", ""),
                    row.get("sbs_source_4", ""),
                ]
                sbs_suttas = [
                    row.get("sbs_sutta_1", ""),
                    row.get("sbs_sutta_2", ""),
                    row.get("sbs_sutta_3", ""),
                    row.get("sbs_sutta_4", ""),
                ]

                for i in range(total_examples):
                    example_index = (index + i) % total_examples
                    sbs_example = sbs_examples[example_index]

                    if sbs_example and all(
                        not self.paragraphs_are_similar_sbs(sbs_example, input_ex, 0.9)
                        for input_ex in input_examples
                        if input_ex
                    ):
                        self.dps_fields.fields["dps_extra_source"].value = sbs_sources[
                            example_index
                        ]
                        self.dps_fields.fields["dps_extra_sutta"].value = sbs_suttas[
                            example_index
                        ]
                        self.dps_fields.fields["dps_extra_example"].value = sbs_example

                        return (example_index + 1) % total_examples

                self.ui.update_message("No unique examples")
                return index

        self.ui.update_message("ID not found")
        return index

    def clean_text(self, e: ft.ControlEvent):
        self.text_field.value = (
            cast(ft.TextField, e.control)
            .value.replace(" ...", "…")
            .replace("...", "…")
            .replace("'nti", "n'ti")
        )
        self.update_counter(e)
        self._active_page.update()
