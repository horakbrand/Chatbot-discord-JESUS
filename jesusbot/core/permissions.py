"""Kontroly oprávnění: co bot v kanálu smí, a jestli jde bezpečně přidělit roli nováčkům.

Používá je panel /nastaveni (sekce Kontrola) i samotné přidělování role –
obojí tak hlásí přesně to samé.
"""

from __future__ import annotations

from typing import List, Optional

import discord

# Oprávnění, která nesmí mít role rozdávaná automaticky každému nováčkovi.
# Kdyby je měla, kdokoli by po připojení mohl server rozbít.
DANGEROUS_PERMISSIONS = {
    "administrator": "správce",
    "manage_guild": "spravovat server",
    "manage_roles": "spravovat role",
    "manage_channels": "spravovat kanály",
    "manage_webhooks": "spravovat webhooky",
    "manage_messages": "spravovat zprávy",
    "manage_nicknames": "spravovat přezdívky",
    "manage_expressions": "spravovat emoji a nálepky",
    "manage_events": "spravovat události",
    "manage_threads": "spravovat vlákna",
    "kick_members": "vyhazovat členy",
    "ban_members": "banovat členy",
    "moderate_members": "umlčet členy",
    "mention_everyone": "zmínit @everyone",
    "mute_members": "ztlumit členy",
    "deafen_members": "ohlušit členy",
    "move_members": "přesouvat členy",
}

# Co bot potřebuje v kanálu, kam píše (embed_links kvůli kartám, read_message_history kvůli úpravám panelu).
CHANNEL_NEEDS = {
    "view_channel": "vidět kanál",
    "send_messages": "posílat zprávy",
    "embed_links": "vkládat odkazy",
    "read_message_history": "číst historii",
}


def dangerous_permissions(role: discord.Role) -> List[str]:
    perms = role.permissions
    return [label for name, label in DANGEROUS_PERMISSIONS.items() if getattr(perms, name, False)]


def unsafe_join_role(guild: discord.Guild, role: discord.Role) -> Optional[str]:
    """Důvod, proč roli NIKDY nedávat nováčkům (nejde opravit pořadím rolí). None = bezpečná."""
    if role.is_default():
        return "@everyone má každý automaticky – vyber jinou roli."
    if role.managed:
        return f"Role {role.name} je spravována integrací nebo botem, proto ji nelze přidělit."
    danger = dangerous_permissions(role)
    if danger:
        return f"Role {role.name} má oprávnění {', '.join(danger)} – nelze ji tedy automaticky přidělovat nováčkům."
    return None


def join_role_problem(guild: discord.Guild, role: Optional[discord.Role]) -> Optional[str]:
    """Proč roli teď nejde přidělit (None = půjde). Zahrnuje i věci, které admin opraví sám."""
    if role is None:
        return "Role už neexistuje – vyber ji znovu."
    unsafe = unsafe_join_role(guild, role)
    if unsafe:
        return unsafe
    me = guild.me
    if me is None or not me.guild_permissions.manage_roles:
        return "Bot potřebuje oprávnění Spravovat role."
    if role >= me.top_role:
        return f"Role {role.name} musí být v seznamu rolí níže než role bota."
    return None


def missing_channel_permissions(channel: discord.abc.GuildChannel) -> List[str]:
    me = channel.guild.me
    if me is None:
        return list(CHANNEL_NEEDS.values())
    perms = channel.permissions_for(me)
    return [label for name, label in CHANNEL_NEEDS.items() if not getattr(perms, name, False)]
