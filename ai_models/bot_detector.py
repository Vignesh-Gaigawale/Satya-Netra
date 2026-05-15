from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from .semantic_clusterer import SemanticClusterer


class CoordinationDetector:
    def __init__(self, model_name=None, load_model=False):
        self.clusterer = SemanticClusterer(
            model_name=model_name or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            load_model=load_model,
        )

    def estimate_bot_probability(self, posts):
        if not posts:
            return 0.0
        author_counts = Counter(p.get("author_id", "unknown") for p in posts)
        hashtag_counts = Counter(tag for p in posts for tag in p.get("hashtags", []))
        repeated_author = max(author_counts.values()) / len(posts)
        repeated_hashtags = min(sum(c for c in hashtag_counts.values() if c > 1) / max(len(posts), 1), 1)
        short_interval = self._temporal_burst_score(posts)
        return round(min(1.0, repeated_author * 0.45 + repeated_hashtags * 0.25 + short_interval * 0.3), 4)

    def detect_campaigns(self, posts, time_window_minutes=30):
        if len(posts) < 2:
            return []
        semantic_groups = self.clusterer.cluster(posts, eps=0.42, min_samples=2)
        campaigns = []
        for group in semantic_groups:
            window_groups = self._group_by_time_and_hashtags(group["posts"], time_window_minutes)
            for idx, rows in enumerate(window_groups):
                if len(rows) < 2:
                    continue
                hashtags = Counter(tag for post in rows for tag in post.get("hashtags", []))
                density = self._density(rows)
                velocity = self._velocity(rows)
                bot_probability = self.estimate_bot_probability(rows)
                risk = round(min(1.0, density * 0.35 + velocity * 0.35 + bot_probability * 0.3), 4)
                if risk < 0.25:
                    continue
                top_tags = [tag for tag, _ in hashtags.most_common(5)]
                campaigns.append(
                    {
                        "name": f"Coordinated cluster {group['cluster_id']}-{idx}",
                        "risk_score": risk,
                        "velocity": velocity,
                        "shared_hashtags": top_tags,
                        "post_ids": [p.get("external_id") or p.get("id") for p in rows],
                        "summary": f"{len(rows)} similar posts in {time_window_minutes}m window using {', '.join(top_tags) or 'shared language'}.",
                    }
                )
        return sorted(campaigns, key=lambda c: c["risk_score"], reverse=True)

    def _group_by_time_and_hashtags(self, posts, window_minutes):
        sorted_posts = sorted(posts, key=lambda p: p.get("created_at") or datetime.now(timezone.utc))
        groups = []
        used = set()
        for i, post in enumerate(sorted_posts):
            if i in used:
                continue
            start = self._as_datetime(post.get("created_at"))
            tags = set(post.get("hashtags", []))
            group = [post]
            used.add(i)
            for j, other in enumerate(sorted_posts[i + 1 :], start=i + 1):
                other_time = self._as_datetime(other.get("created_at"))
                overlap = tags.intersection(other.get("hashtags", []))
                if other_time - start <= timedelta(minutes=window_minutes) and (overlap or not tags):
                    group.append(other)
                    used.add(j)
            groups.append(group)
        return groups

    def _density(self, posts):
        authors = len({p.get("author_id") for p in posts})
        return round(min(1.0, len(posts) / max(authors, 1) / 4), 4)

    def _velocity(self, posts):
        times = [self._as_datetime(p.get("created_at")) for p in posts]
        span_minutes = max((max(times) - min(times)).total_seconds() / 60, 1)
        return round(min(1.0, len(posts) / span_minutes / 2), 4)

    def _temporal_burst_score(self, posts):
        if len(posts) < 2:
            return 0.0
        times = [self._as_datetime(p.get("created_at")) for p in posts]
        span = max((max(times) - min(times)).total_seconds(), 1)
        return min(1.0, len(posts) / span * 60)

    def _as_datetime(self, value):
        if isinstance(value, datetime):
            return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        return datetime.now(timezone.utc)
