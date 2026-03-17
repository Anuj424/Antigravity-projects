"""
drilldown.py — Reusable drill-down engine for Streamlit + Plotly charts.

Usage pattern in app.py:
    from drilldown import DrillDown

    dd = DrillDown("consumption")       # unique key per chart
    level = dd.level                    # 0, 1, 2 …
    path  = dd.path                     # ['Jan', 'Day 5'] for example
    dd.render_breadcrumbs("Consumption")
    # … build and render chart …
    dd.handle_selection(event)          # call after st.plotly_chart
"""

import streamlit as st


class DrillDown:
    """Manages drill-down state for a single chart section."""

    def __init__(self, key: str):
        self.key = f"drill_{key}"
        if self.key not in st.session_state:
            st.session_state[self.key] = []

    # ── Properties ───────────────────────────────────────────────

    @property
    def path(self) -> list:
        """List of selections representing the breadcrumb trail."""
        return st.session_state[self.key]

    @property
    def level(self) -> int:
        """Current drill depth (0 = top level)."""
        return len(self.path)

    # ── Navigation ───────────────────────────────────────────────

    def drill_into(self, value: str):
        """Append a selection and rerun."""
        st.session_state[self.key].append(value)
        st.rerun()

    def drill_back(self):
        """Pop the last selection and rerun."""
        if st.session_state[self.key]:
            st.session_state[self.key].pop()
            st.rerun()

    def reset(self):
        """Return to top level and rerun."""
        st.session_state[self.key] = []
        st.rerun()

    # ── UI Helpers ───────────────────────────────────────────────

    def render_breadcrumbs(self, root_label: str):
        """
        Render a breadcrumb trail with a back button.
        Example output:  [← Back]  Consumption  ›  Jan  ›  Day 5
        """
        parts = [f"**{root_label}**"] + [f"**{p}**" for p in self.path]
        breadcrumb_text = "  ›  ".join(parts)

        cols = st.columns([1, 8])
        with cols[0]:
            if self.level > 0:
                st.button("← Back", key=f"back_{self.key}", on_click=self._pop)
        with cols[1]:
            st.markdown(
                f"<p style='line-height:2.5; color:#94a3b8; font-size:0.95rem;'>"
                f"📍 {breadcrumb_text}</p>",
                unsafe_allow_html=True,
            )

    def handle_selection(self, event, label_key: str = "x", max_level: int = 2):
        """
        Read selection from a plotly on_select event dict.
        If a point was selected and we haven't reached max depth, drill in.

        Parameters
        ----------
        event : dict  — the return value of st.plotly_chart(..., on_select='rerun')
        label_key : str — which field in the point dict holds the label
                          ('x' for bar/line x-axis, 'label' for pie)
        max_level : int — deepest level (0-indexed); at this level we stop drilling.
        """
        if self.level >= max_level:
            return  # already at deepest level

        if event and event.get("selection") and event["selection"].get("points"):
            point = event["selection"]["points"][0]
            # Plotly stores the label in different keys depending on chart type
            value = (
                point.get(label_key)
                or point.get("x")
                or point.get("label")
                or point.get("theta")
            )
            if value is not None:
                self.drill_into(str(value))

    # ── Private ──────────────────────────────────────────────────

    def _pop(self):
        """Callback-safe pop (no rerun, Streamlit handles it)."""
        if st.session_state[self.key]:
            st.session_state[self.key].pop()
