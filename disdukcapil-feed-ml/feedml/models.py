from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Account:
    account_id: str
    created_at: datetime
    followers: int
    following: int
    is_synthetic_buzzer: bool = False  # ground truth, only set by the synthetic generator


@dataclass
class Post:
    post_id: str
    account_id: str
    platform: str  # tiktok | x | instagram | facebook
    text: str
    posted_at: datetime
    hashtags: list = field(default_factory=list)
    stance_truth: str = ""      # synthetic ground truth: pro | critical | neutral
    campaign_truth: str = ""    # synthetic ground truth campaign id ('' = organic)
