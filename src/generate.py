#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit


import secrets
import string

from typing import Optional

from hdwallet.entropies import ENTROPIES
from hdwallet.mnemonics import MNEMONICS
from hdwallet.seeds import SEEDS

# Cardano has its own seeds, but its entropies and mnemonics are the BIP39 ones
CLIENT_ALIASES: dict = {
    "Cardano": "BIP39"
}


def entropy_client(client: str) -> str:
    """
    Get the name of the entropy and mnemonic implementation of a client.

    :param client: The client name.
    :return: The name of the implementation.
    """
    return CLIENT_ALIASES.get(client, client)


def generate_entropy(client: str, strength: int) -> str:
    """
    Generate a new entropy.

    :param client: The client name.
    :param strength: The strength in bits.
    :return: The entropy.
    """
    return ENTROPIES.entropy(entropy_client(client)).generate(strength=strength)


def generate_mnemonic(
    client: str,
    language: str,
    words: Optional[int] = None,
    entropy: Optional[str] = None,
    mnemonic_type: Optional[str] = None,
    groups: Optional[str] = None,
    group_threshold: int = 1
) -> str:
    """
    Generate a mnemonic, a new one of a number of words or the one of an entropy.

    :param client: The client name.
    :param language: The language of the words.
    :param words: The number of words.
    :param entropy: The entropy, used when there is no number of words.
    :param mnemonic_type: The mnemonic type, only for Electrum-V2.
    :param groups: The needed/total shares of each group, like "2/3,3/5", only for SLIP39.
    :param group_threshold: The number of groups that are needed, only for SLIP39.
    :return: The mnemonic, for SLIP39 one share per line.
    """
    mnemonic = MNEMONICS.mnemonic(entropy_client(client))
    kwargs = {"language": language}
    if mnemonic_type:
        kwargs["mnemonic_type"] = mnemonic_type
    if groups is not None:
        kwargs.update(groups=groups, group_threshold=group_threshold)
    if words is not None:
        return mnemonic.from_words(words=words, **kwargs)
    if not entropy:
        raise ValueError("Entropy is required")
    return mnemonic.from_entropy(entropy=entropy, **kwargs)


def generate_seed(
    client: str,
    mnemonic: str,
    passphrase: str = "",
    cardano_type: Optional[str] = None,
    mnemonic_type: Optional[str] = None,
    legacy: bool = False
) -> str:
    """
    Generate the seed of a mnemonic.

    :param client: The client name.
    :param mnemonic: The mnemonic.
    :param passphrase: The passphrase, for the clients that support it.
    :param cardano_type: The Cardano type, only for Cardano.
    :param mnemonic_type: The mnemonic type, only for Electrum-V2.
    :param legacy: Whether the mnemonic is from hdwallet v3.7.1 or earlier, only for Electrum-V2.
    :return: The seed.
    """
    if not mnemonic:
        raise ValueError("Mnemonic is required")
    kwargs = {"mnemonic": mnemonic}
    if client == "Cardano":
        kwargs.update(cardano_type=cardano_type, passphrase=passphrase)
    elif client == "Electrum-V2":
        kwargs.update(mnemonic_type=mnemonic_type, passphrase=passphrase, legacy=legacy)
    elif client in ("BIP39", "SLIP39"):
        kwargs.update(passphrase=passphrase)
    return SEEDS.seed(client).from_mnemonic(**kwargs)


def generate_passphrase(length: int, upper: bool, lower: bool, numbers: bool, symbols: bool) -> str:
    """
    Generate a random passphrase.

    :param length: The number of characters.
    :param upper: Whether to use upper case letters.
    :param lower: Whether to use lower case letters.
    :param numbers: Whether to use numbers.
    :param symbols: Whether to use symbols.
    :return: The passphrase.
    """
    characters = (
        (string.ascii_uppercase if upper else "") + (string.ascii_lowercase if lower else "") +
        (string.digits if numbers else "") + (string.punctuation if symbols else "")
    )
    if not characters:
        raise ValueError("Select at least one kind of characters")
    return "".join(secrets.choice(characters) for _ in range(length))
