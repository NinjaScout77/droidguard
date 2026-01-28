#!/usr/bin/env python3
"""Seed script to create the initial superadmin user.

Usage:
    python scripts/seed_superadmin.py --email admin@example.com --password SecurePass123! --name "Admin User"
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password, validate_password_strength
from app.models.models import User, UserRole


async def create_superadmin(email: str, password: str, name: str) -> None:
    """Create a superadmin user.

    Args:
        email: Superadmin email address.
        password: Superadmin password (will be hashed).
        name: Superadmin name.

    Raises:
        ValueError: If password is weak or superadmin already exists.
    """
    # Validate password strength
    is_valid, error_msg = validate_password_strength(password)
    if not is_valid:
        raise ValueError(f"Password validation failed: {error_msg}")

    async with AsyncSessionLocal() as db:
        # Check if superadmin already exists
        result = await db.execute(
            select(User).where(User.role == UserRole.SUPERADMIN)
        )
        existing_superadmin = result.scalar_one_or_none()

        if existing_superadmin:
            raise ValueError(
                f"Superadmin already exists: {existing_superadmin.email}. "
                "Only one superadmin can exist in the system."
            )

        # Check if email is already taken
        result = await db.execute(
            select(User).where(User.email == email)
        )
        existing_user = result.scalar_one_or_none()

        if existing_user:
            raise ValueError(f"Email {email} is already registered.")

        # Create superadmin user
        superadmin = User(
            email=email,
            password_hash=hash_password(password),
            name=name,
            role=UserRole.SUPERADMIN,
            team_id=None,  # Superadmin has no team
            is_active=True,
            is_verified=True,  # Pre-verify superadmin
        )

        db.add(superadmin)
        await db.commit()
        await db.refresh(superadmin)

        print(f"✅ Superadmin created successfully!")
        print(f"   Email: {superadmin.email}")
        print(f"   Name: {superadmin.name}")
        print(f"   Role: {superadmin.role.value}")
        print(f"   ID: {superadmin.id}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Create the initial superadmin user for DroidGuard AI"
    )
    parser.add_argument(
        "--email",
        required=True,
        help="Superadmin email address"
    )
    parser.add_argument(
        "--password",
        required=True,
        help="Superadmin password (must meet strength requirements)"
    )
    parser.add_argument(
        "--name",
        required=True,
        help="Superadmin name"
    )

    args = parser.parse_args()

    print("Creating superadmin user...")
    print(f"Email: {args.email}")
    print(f"Name: {args.name}")
    print()

    try:
        asyncio.run(create_superadmin(args.email, args.password, args.name))
    except ValueError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
