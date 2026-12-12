"""Personalised dashboard & cold-start feed service (zero fabricated metrics)."""

from __future__ import annotations

from app.models.user import User


def build_personalised_feed(user: User) -> list[dict]:
    """
    Generate honest, cold-start personalised recommendations driven by the user's
    selected account_type, niche, skills, platforms, and interests.
    """
    profile = user.profile
    niche = (profile.niche if profile and profile.niche else "").strip()
    niche_label = niche or "your niche"
    account_type = user.account_type or "creator"
    platforms = (profile.social_platforms if profile else None) or []
    skills = (profile.skills if profile else None) or []

    feed: list[dict] = []

    if account_type == "creator":
        feed.extend(
            [
                {
                    "id": "rec-creator-hook",
                    "category": "Content Idea",
                    "title": f"High-retention 30-second breakdown in {niche_label}",
                    "description": (
                        f"Structure your next short around a contrarian myth or behind-the-scenes "
                        f"workflow tailored for {niche_label} audiences."
                    ),
                    "source": "cold_start_personalisation",
                    "action_label": "Complete Onboarding" if not user.onboarding_completed else "Plan in Studio (Phase 3)",
                },
                {
                    "id": "rec-creator-collab",
                    "category": "Collaboration",
                    "title": f"Find editors & thumbnail designers for {niche_label}",
                    "description": "Connect with specialist freelancers on SocialP Hire once marketplace launches in Phase 7.",
                    "source": "cold_start_personalisation",
                    "action_label": "Update Skills & Niche",
                },
            ]
        )
    elif account_type == "freelancer":
        skill_text = ", ".join(skills[:3]) if skills else "your creative services"
        feed.extend(
            [
                {
                    "id": "rec-freelancer-profile",
                    "category": "Marketplace Readiness",
                    "title": f"Position your {skill_text} profile for {niche_label} brands",
                    "description": "Add a clear bio, public username, and target platforms so businesses can discover you in SocialP Hire.",
                    "source": "cold_start_personalisation",
                    "action_label": "Refine Profile",
                },
                {
                    "id": "rec-freelancer-niche",
                    "category": "Growth Tip",
                    "title": f"Specialise packages around {niche_label} creators",
                    "description": "Creators actively look for domain-aware editors, designers, and strategists rather than generic pitches.",
                    "source": "cold_start_personalisation",
                    "action_label": "Explore Roadmap",
                },
            ]
        )
    elif account_type in ("business", "agency"):
        category = (profile.business_category if profile and profile.business_category else None) or niche_label
        feed.extend(
            [
                {
                    "id": "rec-biz-calendar",
                    "category": "Campaign Readiness",
                    "title": f"Build a multi-platform launch plan for {category}",
                    "description": "Align organic short-form video, community posts, and creator collaborations from one workspace.",
                    "source": "cold_start_personalisation",
                    "action_label": "Review Profile Settings",
                },
                {
                    "id": "rec-biz-hire",
                    "category": "Talent Discovery",
                    "title": f"Shortlist niche creators & editors in {category}",
                    "description": "Prepare your campaign brief to recruit vetted freelancers and brand collaborators.",
                    "source": "cold_start_personalisation",
                    "action_label": "Configure Business Profile",
                },
            ]
        )
    else:
        feed.append(
            {
                "id": "rec-general-explore",
                "category": "Community",
                "title": f"Follow topics and creators in {niche_label}",
                "description": "Your SocialP feed adapts as you refine your interests, skills, and connected channels.",
                "source": "cold_start_personalisation",
                "action_label": "Personalise Interests",
            }
        )

    if platforms:
        feed.append(
            {
                "id": "rec-platform-readiness",
                "category": "Channel Setup",
                "title": f"OAuth connection ready for {', '.join(platforms[:4])}",
                "description": "Official OAuth social account linking arrives in Phase 3. SocialP will never ask for your social passwords.",
                "source": "platform_roadmap",
                "action_label": "View Status",
            }
        )

    return feed


def get_dashboard_overview(user: User) -> dict:
    """Return real account state and honest empty/unavailable metrics for Phase 1."""
    profile = user.profile
    checklist = [
        {
            "key": "verified_contact",
            "label": "Verify email or mobile via OTP",
            "completed": bool(user.is_verified),
        },
        {
            "key": "onboarding",
            "label": "Choose account type, niche, and goals",
            "completed": bool(user.onboarding_completed),
        },
        {
            "key": "username",
            "label": "Claim your unique SocialP username",
            "completed": bool(profile and profile.username),
        },
        {
            "key": "social_oauth",
            "label": "Connect social channels via official OAuth (Phase 3)",
            "completed": False,
        },
    ]

    return {
        "user": user.to_public_dict(),
        "metrics": {
            "connected_accounts_count": 0,
            "scheduled_posts_count": 0,
            "ai_credits_balance": user.ai_credits_balance,
            "subscription_tier": user.subscription_tier,
            "analytics_status": {
                "available": False,
                "reason": "No social accounts connected yet. Metrics appear only after official OAuth connection.",
                "source": "live_database",
            },
        },
        "setup_checklist": checklist,
        "personalised_feed": build_personalised_feed(user),
    }
