import json
from db import get_quick_stats


class StatsService:
    def __init__(self, labels_short):
        self.labels_short = labels_short

    @staticmethod
    def _format_percent(count, total):
        return round((count / total) * 100, 1) if total else 0

    def _build_chart_spec(self, chart_data):
        has_real_data = any(item["count"] > 0 for item in chart_data)

        if has_real_data:
            spec = {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "data": {"values": chart_data},
                "mark": {"type": "arc", "innerRadius": 60},
                "encoding": {
                    "theta": {"field": "count", "type": "quantitative"},
                    "color": {
                        "field": "label",
                        "type": "nominal",
                        "scale": {"range": ["#ffc107", "#00e676"]},
                        "legend": None,
                    },
                    "tooltip": [
                        {"field": "label", "type": "nominal", "title": "Loại rác"},
                        {"field": "count", "type": "quantitative", "title": "Số lượt"},
                        {"field": "percent", "type": "quantitative", "title": "Tỉ lệ (%)"},
                    ],
                },
                "view": {"stroke": None},
                "background": "rgba(0,0,0,0)",
                "width": 320,
                "height": 320,
            }
        else:
            spec = {
                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                "data": {"values": chart_data},
                "mark": {"type": "bar", "cornerRadiusTopLeft": 6, "cornerRadiusTopRight": 6},
                "encoding": {
                    "x": {"field": "label", "type": "nominal", "title": ""},
                    "y": {"field": "count", "type": "quantitative", "title": "Số lượt"},
                    "color": {
                        "field": "label",
                        "type": "nominal",
                        "scale": {"range": ["#ffc107", "#00e676"]},
                        "legend": None,
                    },
                    "tooltip": [
                        {"field": "label", "type": "nominal", "title": "Loại rác"},
                        {"field": "count", "type": "quantitative", "title": "Số lượt"},
                    ],
                },
                "background": "rgba(0,0,0,0)",
                "width": 320,
                "height": 320,
            }

        return json.dumps(spec)

    def prepare_dashboard_stats(self):
        raw = get_quick_stats()

        distribution = raw.get("distribution", [])
        distribution_map = {row["label_short"]: row for row in distribution}

        today_counts = {
            label: int(distribution_map.get(label, {}).get("today_count") or 0)
            for label in self.labels_short
        }
        month_counts = {
            label: int(distribution_map.get(label, {}).get("month_count") or 0)
            for label in self.labels_short
        }
        overall_counts = {
            label: int(distribution_map.get(label, {}).get("total_count") or 0)
            for label in self.labels_short
        }

        today_total = raw.get("today_total", 0)
        month_total = raw.get("month_total", 0)

        today_percentages = {
            label: self._format_percent(today_counts[label], today_total)
            for label in self.labels_short
        }
        month_percentages = {
            label: self._format_percent(month_counts[label], month_total)
            for label in self.labels_short
        }

        chart_data = []
        total_overall = sum(overall_counts.values())
        for label in self.labels_short:
            chart_data.append(
                {
                    "label": "Hữu cơ (O)" if label == "O" else "Tái chế (R)",
                    "count": overall_counts[label],
                    "percent": self._format_percent(overall_counts[label], total_overall)
                    if total_overall
                    else 0,
                }
            )

        chart_spec = self._build_chart_spec(chart_data)

        stats_context = {
            "today_total": today_total,
            "month_total": month_total,
            "today_percentages": today_percentages,
            "month_percentages": month_percentages,
            "today_counts": today_counts,
            "month_counts": month_counts,
            "chart_empty": total_overall == 0,
        }

        return stats_context, chart_spec

