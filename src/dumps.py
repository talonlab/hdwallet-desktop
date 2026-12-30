#!/usr/bin/env python3

# Copyright © 2020-2024, Meheret Tesfaye Batu <meherett.batu@gmail.com>
#             2024, Abenezer Lulseged Wube <itsm3abena@gmail.com>
#             2024, Eyoel Tadesse <eyoel_tadesse@proton.me>
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://opensource.org/license/mit

import csv
import inspect
import functools
import time
import json
import os
import re
from typing import *
from collections import OrderedDict

from PySide6.QtWidgets import (
    QPushButton, QFileDialog, QComboBox, QFrame
)
from PySide6.QtCore import QThreadPool

from bip38 import (
    cryptocurrencies, BIP38
)

from hdwallet import HDWallet
from hdwallet.hds import HDS
from hdwallet.eccs import ECCS
from hdwallet.consts import (
    MODES as ELECTRUM_V2_MODES, SLIP10_SECP256K1_CONST
)
from hdwallet.cryptocurrencies import (
    Cardano, Polkadot, CRYPTOCURRENCIES
)
from hdwallet.entropies import (
    AlgorandEntropy, ALGORAND_ENTROPY_STRENGTHS,
    BIP39Entropy, BIP39_ENTROPY_STRENGTHS,
    ElectrumV1Entropy, ELECTRUM_V1_ENTROPY_STRENGTHS,
    ElectrumV2Entropy, ELECTRUM_V2_ENTROPY_STRENGTHS,
    MoneroEntropy, MONERO_ENTROPY_STRENGTHS,
    ENTROPIES
)
from hdwallet.mnemonics import (
    AlgorandMnemonic, ALGORAND_MNEMONIC_WORDS, ALGORAND_MNEMONIC_LANGUAGES,
    BIP39Mnemonic, BIP39_MNEMONIC_WORDS, BIP39_MNEMONIC_LANGUAGES,
    ElectrumV1Mnemonic, ELECTRUM_V1_MNEMONIC_WORDS, ELECTRUM_V1_MNEMONIC_LANGUAGES,
    ElectrumV2Mnemonic, ELECTRUM_V2_MNEMONIC_WORDS, ELECTRUM_V2_MNEMONIC_LANGUAGES, ELECTRUM_V2_MNEMONIC_TYPES,
    MoneroMnemonic, MONERO_MNEMONIC_WORDS, MONERO_MNEMONIC_LANGUAGES,
    MNEMONICS
)
from hdwallet.seeds import (
    AlgorandSeed,
    BIP39Seed,
    CardanoSeed,
    ElectrumV1Seed,
    ElectrumV2Seed,
    MoneroSeed,
    SEEDS
)
from hdwallet.derivations import (
    IDerivation, DERIVATIONS,
    CustomDerivation, BIP44Derivation, BIP49Derivation, BIP84Derivation,
    BIP86Derivation, ElectrumDerivation, CIP1852Derivation, MoneroDerivation, HDWDerivation,
    LNURLAuthDerivation, CHANGES
)
from hdwallet.exceptions import (
    Error, MnemonicError, DerivationError
)
from hdwallet.wif import private_key_to_wif

from src.utils.worker import (
    Worker, WorkerSignals
)

from src.utils import (
    update_border_class, clear_borders_class, normalized_mnemonic_types, settings
)


class Dumps:

    DEFAULT_CUSTOM_PATH: str = "m/0'/0-1"
    crypto_path: Optional[str] = None  # The path filled in for the last cryptocurrency that needed its own

    def __init__(self, app):
        self.app = app
        self.ui = app.ui
        self._setup_dump_stack()

    def _setup_dump_stack(self):

        self.errboxes = [
            self.ui.dumpsStackQGroupBox,
            self.ui.derivationQGroupBox,
            self.ui.dumpsFormatKeysContainerQGroupBox
        ]

        self.ui.dumpsSaveAndGenerateQPushButton.clicked.connect(
            lambda: self._dumps(save=True)
        )
        self.ui.dumpsGenerateQPushButton.clicked.connect(self._dumps)

        self.validation_rules = {
            "Entropy": {
                "min_length": 32,
                "max_length": 128
            },
            "Staking Public Key": {
                "pattern": "^[0-9a-fA-F]*$"
            },
            "Payment ID": {
                "required": False,
                "pattern": "^[0-9a-fA-F]*$"
            }
        }

        self.stack_hd_widgets = {
            "Algorand": "bipsPageQWidget",
            "BIP32": "bipsPageQWidget",
            "BIP44": "bipsPageQWidget",
            "BIP49": "bipsPageQWidget",
            "BIP84": "bipsPageQWidget",
            "BIP86": "bipsPageQWidget",
            "BIP141": "bipsPageQWidget",
            "Cardano": "cardanoPageQWidget",
            "Electrum-V1": "electrumV1PageQWidget",
            "Electrum-V2": "electrumV2PageQWidget",
            "Monero": "moneroPageQWidget"
        }

        self.hd_undrivable_methods = {
            "Algorand": ["Private Key", "Public Key"],
            "BIP32": ["WIF", "Private Key", "Public Key"],
            "BIP44": ["WIF", "Private Key", "Public Key"],
            "BIP49": ["WIF", "Private Key", "Public Key"],
            "BIP84": ["WIF", "Private Key", "Public Key"],
            "BIP86": ["WIF", "Private Key", "Public Key"],
            "BIP141": ["WIF", "Private Key", "Public Key"],
            "Electrum-V1": [],
            "Electrum-V2": [],
            "Cardano": ["Private Key", "Public Key"],
            "Monero": []
        }

        self.hd_allowed_derivation = {
            "Algorand": ["Custom", "BIP44"],
            "AlgorandXPUB": ["Custom"],
            "BIP32": ["Custom", "BIP44", "BIP49", "BIP84", "BIP86", "BIP141", "CIP1852", "HDW", "LNURL-Auth"],
            "BIP32XPUB": ["Custom", "BIP141"],
            "BIP44": ["BIP44"],
            "BIP49": ["BIP49"],
            "BIP84": ["BIP84"],
            "BIP86": ["BIP86"],
            "BIP141": ["Custom", "BIP44", "BIP49", "BIP84", "BIP86", "BIP141", "CIP1852", "HDW"],
            "Cardano": ["Custom", "BIP44", "CIP1852"],
            "CardanoXPUB": ["Custom"],
            "Electrum-V1": ["Electrum"],
            "Electrum-V2": ["Electrum"],
            "Monero": ["Monero"]
        }
        
        self.derivation_tab = OrderedDict()

        self.derivation_tab["Custom"] = {
            "button": self.ui.customTabQPushButton,
            "widget": "customQStackedWidgetPage"
        }

        self.derivation_tab["BIP44"] = {
            "button": self.ui.bip44TabQPushButton,
            "widget": "bip44QStackedWidgetPage"
        }

        self.derivation_tab["BIP49"] = {
            "button": self.ui.bip49TabQPushButton,
            "widget": "bip49QStackedWidgetPage"
        }

        self.derivation_tab["BIP84"] = {
            "button": self.ui.bip84TabQPushButton,
            "widget": "bip84QStackedWidgetPage"
        }

        self.derivation_tab["BIP86"] = {
            "button": self.ui.bip86TabQPushButton,
            "widget": "bip86QStackedWidgetPage"
        }

        self.derivation_tab["CIP1852"] = {
            "button": self.ui.cip1852TabQPushButton,
            "widget": "cip1852QStackedWidgetPage"
        }

        self.derivation_tab["Electrum"] = {
            "button": self.ui.electrumTabQPushButton,
            "widget": "electrumQStackedWidgetPage"
        }

        self.derivation_tab["Monero"] = {
            "button": self.ui.moneroTabQPushButton,
            "widget": "moneroQStackedWidgetPage"
        }

        self.derivation_tab["HDW"] = {
            "button": self.ui.hdwTabQPushButton,
            "widget": "hdwQStackedWidgetPage"
        }

        self.derivation_tab["LNURL-Auth"] = {
            "button": self.ui.lnurlAuthTabQPushButton,
            "widget": "lnurlAuthQStackedWidgetPage"
        }

        self.stack_from_widgets = {
            "bipsPageQWidget": {
                "StackWidget": "bipQStackedWidget",
                "Entropy": "bipFromEntropyQStackedWidget",
                "Mnemonic": "bipFromMnemonicQStackedWidget",
                "Private Key": "bipFromPrivateKeyQStackedWidget",
                "Public Key": "bipFromPublicKeyQStackedWidget",
                "Seed": "bipFromSeedQStackedWidget",
                "WIF": "bipFromWIFQStackedWidget",
                "XPrivate Key": "bipFromXPrivateKeyQStackedWidget",
                "XPublic Key": "bipFromXPublicKeyQStackedWidget"
            },
            "cardanoPageQWidget": {
                "StackWidget": "cardanoQStackedWidget",
                "Entropy": "cardanoFromEntropyQStackedWidget",
                "Mnemonic": "cardanoFromMnemonicQStackedWidget",
                "Private Key": "cardanoFromPrivateKeyQStackedWidget",
                "Public Key": "cardanoFromPublicKeyQStackedWidget",
                "Seed": "cardanoFromSeedQStackedWidget",
                "XPrivate Key": "cardanoFromXPrivateKeyQStackedWidget",
                "XPublic Key": "cardanoFromXPublicKeyQStackedWidget"
            },
            "electrumV1PageQWidget": {
                "StackWidget": "electrumV1QStackedWidget",
                "Entropy": "electrumV1FromEntropyQStackedWidget",
                "Mnemonic": "electrumV1FromMnemonicQStackedWidget",
                "Private Key": "electrumV1FromPrivateKeyQStackedWidget",
                "Public Key": "electrumV1FromPublicKeyQStackedWidget",
                "Seed": "electrumV1FromSeedQStackedWidget",
                "WIF": "electrumV1FromWIFQStackedWidget",
            },
            "electrumV2PageQWidget": {
                "StackWidget": "electrumV2QStackedWidget",
                "Entropy": "electrumV2FromEntropyQStackedWidget",
                "Mnemonic": "electrumV2FromMnemonicQStackedWidget",
                "Seed": "electrumV2FromSeedQStackedWidget",
            },
            "moneroPageQWidget": {
                "StackWidget": "moneroQStackedWidget",
                "Entropy": "moneroFromEntropyQStackedWidget",
                "Mnemonic": "moneroFromMnemonicQStackedWidget",
                "Private Key": "moneroFromPrivateKeyQStackedWidget",
                "Seed": "moneroFromSeedQStackedWidget",
                "Spend Private Key": "moneroFromSpendPrivateKeyQStackedWidget",
                "Watch Only": "moneroFromWatchOnlyQStackedWidget",
            }
        }

        # BIP38 classes are named like "BitcoinGold" while HDWallet names are like "Bitcoin-Gold"
        self.bip38_cryptocurrencies = {
            self._bip38_key(name): cls for name, cls in inspect.getmembers(cryptocurrencies, inspect.isclass)
            if issubclass(cls, cryptocurrencies.ICryptocurrency)
        }

        self.custom_paths = {
            "Custom": None,
            "Bitcoin Core": "m/0'/0'",
            "blockchain.info": "m/44'/0'/0'",
            "MultiBit HD": "m/0'/0",
            "Coinomi, Ledger": "m/44'/0'/0'",
            "QiWallet": "m/88'/0'/0'"
        }

        for name, data in self.derivation_tab.items():
            data["button"].clicked.connect(
                functools.partial(self.derivation_tab_changed, data["widget"], data["button"]))

        self._update_terminal_state(False, False)
        self.ui.stopTerminalQPushButton.clicked.connect(
            lambda: self._update_terminal_state(False, True)
        )

        self.bips_sematic_combos = [
            self.ui.bipFromEntropySemanticsQComboBox,
            self.ui.bipFromMnemonicSemanticsQComboBox,
            self.ui.bipFromPrivateKeySemanticsQComboBox,
            self.ui.bipFromPublicKeySemanticsQComboBox,
            self.ui.bipFromSeedSemanticsQComboBox,
            self.ui.bipFromWIFSemanticsQComboBox,
            self.ui.bipFromXPrivateKeySemanticsQComboBox,
            self.ui.bipFromXPublicKeySemanticsQComboBox
        ]

        # Filled with the clients of the selected cryptocurrency
        self.bip_client_combo_boxes = [
            (self.ui.bipFromEntropyClientQComboBox, self.ui.bipFromEntropyClientContainerQFrame),
            (self.ui.bipFromMnemonicClientQComboBox, self.ui.bipFromMnemonicClientContainerQFrame),
            (self.ui.bipFromSeedClientQComboBox, self.ui.bipFromSeedClientContainerQFrame)
        ]

        self.cardano_client_combo_boxes = [
            self.ui.cardanoFromEntropyClientQComboBox,
            self.ui.cardanoFromMnemonicClientQComboBox,
            self.ui.cardanoFromSeedClientQComboBox
        ]

        self.electrumv1_client_combo_boxes = [
            self.ui.electrumV1FromEntropyClientQComboBox,
            self.ui.electrumV1FromMnemonicClientQComboBox,
            self.ui.electrumV1FromSeedClientQComboBox
        ]

        self.electrumv2_client_combo_boxes = [
            self.ui.electrumV2FromEntropyClientQComboBox,
            self.ui.electrumV2FromMnemonicClientQComboBox,
            self.ui.electrumV2FromSeedClientQComboBox
        ]

        self.monero_client_combo_boxes = [
            self.ui.moneroFromEntropyClientQComboBox,
            self.ui.moneroFromMnemonicClientQComboBox,
            self.ui.moneroFromSeedClientQComboBox
        ]

        combo_boxes_with_clients = [
            (self.cardano_client_combo_boxes, ["Cardano", "BIP39"]),
            (self.electrumv1_client_combo_boxes, ["Electrum-V1"]),
            (self.electrumv2_client_combo_boxes, ["Electrum-V2"]),
            (self.monero_client_combo_boxes, ["Monero"])
        ]

        for combo_box_list, clients in combo_boxes_with_clients:
            for combo_box in combo_box_list:
                combo_box.addItems(clients) if len(clients) > 1 else combo_box.addItem(clients[0])
                combo_box.setCurrentIndex(0)

                if clients == ["Cardano", "BIP39"]:
                    if "BIP39" in clients:
                        self.ui.cardanoFromEntropyClientQComboBox.setCurrentIndex(clients.index("BIP39"))
                        self.ui.cardanoFromMnemonicClientQComboBox.setCurrentIndex(clients.index("BIP39"))
                    else:
                        combo_box.setCurrentIndex(clients.index("Cardano"))

        self.ui.customClientQComboBox.clear()
        self.ui.customClientQComboBox.addItems(self.custom_paths.keys())
        self.ui.customClientQComboBox.currentIndexChanged.connect(self._custom_path_client_changed)
        self.ui.customClientQComboBox.setCurrentIndex(0)

        self.ui.hdwEccQLineEdit.setText(str(ECCS.names()))
        self.ui.hdwEccQFrame.setEnabled(False)

        self.ui.dumpsExcludeOrIncludeQLabel.setText("Exclude")
        self.ui.dumpsFormatQComboBox.currentTextChanged.connect(self._dump_format_changed)

        self.ui.dumpsHdQComboBox.currentIndexChanged.connect(self._dump_hd_changed)
        self.ui.dumpsFromQComboBox.currentIndexChanged.connect(self._dump_from_changed)

        self.ui.dumpsCryptocurrencyQComboBox.clear()
        self.ui.dumpsCryptocurrencyQComboBox.addItems(CRYPTOCURRENCIES.names())
        self.ui.dumpsCryptocurrencyQComboBox.currentIndexChanged.connect(self._dumps_crypto_change)
        self.ui.dumpsCryptocurrencyQComboBox.setCurrentText("Bitcoin")

        self.ui.bipFromEntropyLanguageQComboBox.clear()
        self.ui.bipFromEntropyLanguageQComboBox.addItems([i.title() for i in BIP39Mnemonic.languages])
        self.ui.bipFromEntropyLanguageQComboBox.setCurrentText("English")

        self.ui.cardanoFromEntropyLanguageQComboBox.clear()
        self.ui.cardanoFromEntropyLanguageQComboBox.addItems([i.title() for i in BIP39Mnemonic.languages])
        self.ui.cardanoFromEntropyLanguageQComboBox.setCurrentText("English")

        self.ui.electrumV1FromEntropyLanguageQComboBox.clear()
        self.ui.electrumV1FromEntropyLanguageQComboBox.addItems([i.title() for i in ElectrumV1Mnemonic.languages])
        self.ui.electrumV1FromEntropyLanguageQComboBox.setCurrentText("English")

        self.ui.electrumV2FromEntropyLanguageQComboBox.clear()
        self.ui.electrumV2FromEntropyLanguageQComboBox.addItems([i.title() for i in ElectrumV2Mnemonic.languages])
        self.ui.electrumV2FromEntropyLanguageQComboBox.setCurrentText("English")

        self.ui.moneroFromEntropyLanguageQComboBox.clear()
        self.ui.moneroFromEntropyLanguageQComboBox.addItems([i.title() for i in MoneroMnemonic.languages])
        self.ui.moneroFromEntropyLanguageQComboBox.setCurrentText("English")

        electrum_v2_modes = [i.title() for i in ELECTRUM_V2_MODES.get_modes()]

        self.ui.electrumV2FromEntropyMnemonicTypeQComboBox.addItems(normalized_mnemonic_types())
        self.ui.electrumV2FromEntropyModeQComboBox.addItems(electrum_v2_modes)
        self.ui.electrumV2FromEntropyMnemonicTypeQComboBox.setCurrentIndex(0)
        self.ui.electrumV2FromEntropyModeQComboBox.setCurrentIndex(0)

        self.ui.electrumV2FromMnemonicMnemonicTypeQComboBox.addItems(normalized_mnemonic_types())
        self.ui.electrumV2FromMnemonicModeQComboBox.addItems(electrum_v2_modes)
        self.ui.electrumV2FromMnemonicMnemonicTypeQComboBox.setCurrentIndex(0)
        self.ui.electrumV2FromMnemonicModeQComboBox.setCurrentIndex(0)

        self.ui.electrumV2FromSeedModeQComboBox.addItems(electrum_v2_modes)
        self.ui.electrumV2FromSeedModeQComboBox.setCurrentIndex(0)

        for mode, public_key_type in (
            (self.ui.electrumV2FromEntropyModeQComboBox, self.ui.electrumV2FromEntropyPublicKeyTypeQComboBox),
            (self.ui.electrumV2FromMnemonicModeQComboBox, self.ui.electrumV2FromMnemonicPublicKeyTypeQComboBox),
            (self.ui.electrumV2FromSeedModeQComboBox, self.ui.electrumV2FromSeedPublicKeyTypeQComboBox)
        ):
            mode.currentTextChanged.connect(functools.partial(self._electrum_v2_mode_changed, public_key_type))

        # BIPs WIF BIP38 events
        self.ui.bipFromWIFBIP38PassphraseContainerQFrame.setEnabled(False)
        self.ui.bipFromWIFBIP38PassphraseQLineEdit.setEnabled(False)
        self.ui.bipFromWIFBIP38PassphraseQCheckBox.setChecked(False)
        self.ui.bipFromWIFBIP38PassphraseQCheckBox.toggled.connect(
            lambda:
                self._bip38_toggled(
                    self.ui.bipFromWIFBIP38PassphraseQCheckBox,
                    self.ui.bipFromWIFBIP38PassphraseQLineEdit,
                    self.ui.bipFromWIFQLabel,
                    self.ui.bipFromWIFBIP38PassphraseContainerQFrame
                )
        )

        # ElectrumV2 WIF BIP38 events
        self.ui.electrumV1FromWIFBIP38PassphraseContainerQFrame.setEnabled(False)
        self.ui.electrumV1FromWIFBIP38PassphraseQLineEdit.setEnabled(False)
        self.ui.electrumV1FromWIFBIP38PassphraseQCheckBox.setChecked(False)
        self.ui.electrumV1FromWIFBIP38PassphraseQCheckBox.toggled.connect(
            lambda:
                self._bip38_toggled(
                    self.ui.electrumV1FromWIFBIP38PassphraseQCheckBox,
                    self.ui.electrumV1FromWIFBIP38PassphraseQLineEdit,
                    self.ui.electrumV1FromWIFQLabel,
                    self.ui.electrumV1FromWIFBIP38PassphraseContainerQFrame
                )
        )

        self.ui.dumpsExcludeOrIncludeQLineEdit.setPlaceholderText(
            "eg. root,indexes" if self.ui.dumpsFormatQComboBox.currentText() == "JSON" else "eg. at:path,address"
        )

        self.ui.dumpsFormatQComboBox.currentTextChanged.connect(
            lambda text: self.ui.dumpsExcludeOrIncludeQLineEdit.setPlaceholderText(
                "eg. root,indexes" if text == "JSON" else "eg. at:path,address"
            )
        )

        cardano_and_address_type = [
            (
                self.ui.cardanoFromEntropyCardanoTypeQComboBox,
                self.ui.cardanoFromEntropyAddressTypeQComboBox,
                self.ui.cardanoFromEntropyStakingQLineEdit,
                self.ui.cardanoFromEntropyAddressTypeContainerQFrame,
                self.ui.cardanoFromEntropyStakingContainerQFrame
            ),
            (
                self.ui.cardanoFromMnemonicCardanoTypeQComboBox,
                self.ui.cardanoFromMnemonicAddressTypeQComboBox,
                self.ui.cardanoFromMnemonicStakingQLineEdit,
                self.ui.cardanoFromMnemonicAddressTypeContainerQFrame,
                self.ui.cardanoFromMnemonicStakingContainerQFrame

            ),
            (
                self.ui.cardanoFromPrivateKeyCardanoTypeQComboBox,
                self.ui.cardanoFromPrivateKeyAddressTypeQComboBox,
                self.ui.cardanoFromPrivateKeyStakingQLineEdit,
                self.ui.cardanoFromPrivateKeyAddressTypeContainerQFrame,
                self.ui.cardanoFromPrivateKeyStakingContainerQFrame
            ),
            (
                self.ui.cardanoFromPublicKeyCardanoTypeQComboBox,
                self.ui.cardanoFromPublicKeyAddressTypeQComboBox,
                self.ui.cardanoFromPublicKeyStakingQLineEdit,
                self.ui.cardanoFromPublicKeyAddressTypeContainerQFrame,
                self.ui.cardanoFromPublicKeyStakingContainerQFrame
            ),
            (
                self.ui.cardanoFromSeedCardanoTypeQComboBox,
                self.ui.cardanoFromSeedAddressTypeQComboBox,
                self.ui.cardanoFromSeedStakingQLineEdit,
                self.ui.cardanoFromSeedAddressTypeContainerQFrame,
                self.ui.cardanoFromSeedStakingContainerQFrame
            ),
            (
                self.ui.cardanoFromXPrivateKeyCardanoTypeQComboBox,
                self.ui.cardanoFromXPrivateKeyAddressTypeQComboBox,
                self.ui.cardanoFromXPrivateKeyStakingQLineEdit,
                self.ui.cardanoFromXPrivateKeyAddressTypeContainerQFrame,
                self.ui.cardanoFromXPrivateKeyStakingContainerQFrame
            ),
            (
                self.ui.cardanoFromXPublicKeyCardanoTypeQComboBox,
                self.ui.cardanoFromXPublicKeyAddressTypeQComboBox,
                self.ui.cardanoFromXPublicKeyStakingQLineEdit,
                self.ui.cardanoFromXPublicKeyAddressTypeContainerQFrame,
                self.ui.cardanoFromXPublicKeyStakingContainerQFrame
            ),
        ]


        #list of cardano types
        cardano_list = [i.title() for i in Cardano.TYPES.get_cardano_types()]

        #Byron options removed from private and public 
        removed_list_pri =[
            self.ui.cardanoFromPrivateKeyCardanoTypeQComboBox,
            self.ui.cardanoFromPublicKeyCardanoTypeQComboBox
        ]
        cardano_list_removed = [item for item in cardano_list if not item.lower().startswith('byron')]

        #list of address
        c_address_list = ["Payment", "Staking"]

        for pair in cardano_and_address_type:
            if isinstance(pair[0], QComboBox):
                pair[0].clear()
            if isinstance(pair[1], QComboBox):
                pair[1].clear()
            if pair[0] in removed_list_pri:
                pair[0].addItems(cardano_list_removed)
                pair[0].setCurrentIndex(0)#set selected combo to Shelly-Icarus
            else:
                pair[0].addItems(cardano_list)   
                pair[0].setCurrentIndex(3)#set selected combo to Shelly-Icarus

            pair[1].addItems(c_address_list)
            pair[0].currentIndexChanged.connect(functools.partial(self.__pair_ca_address_type, pair[1], pair[0], pair[3]))
            pair[1].currentIndexChanged.connect(functools.partial(self.__pair_addr_staking, pair[1], pair[2], pair[4]))
            pair[2].setEnabled(False)
            pair[4].setEnabled(False)

            pair[1].setCurrentIndex(0)
            

        self.ui.cardanoFromXPublicKeyStrictQCheckBox.setChecked(True)
        self.ui.cardanoFromXPrivateKeyStrictQCheckBox.setChecked(True)
        self.ui.bipFromXPrivateKeyStrictQCheckBox.setChecked(True)
        self.ui.bipFromXPublicKeyStrictQCheckBox.setChecked(True)

    @staticmethod
    def _electrum_v2_mode_changed(public_key_type: QComboBox, mode: str) -> None:
        # Electrum uses compressed public keys for its segwit wallets
        public_key_type.setCurrentText("Compressed" if mode.lower() == ELECTRUM_V2_MODES.SEGWIT else "Uncompressed")

    @staticmethod
    def _bip38_key(name: str) -> str:
        return re.sub(r"[^a-z0-9]", "", name.lower())

    def _decrypt_bip38(self, encrypted_wif: str, passphrase: str, cryptocurrency, network: str) -> str:
        """
        Decrypt a BIP38 encrypted WIF.

        :param encrypted_wif: The encrypted WIF.
        :param passphrase: The passphrase.
        :param cryptocurrency: The HDWallet cryptocurrency.
        :param network: The network name.
        :return: The WIF.
        """
        decrypted = BIP38(
            cryptocurrency=self.bip38_cryptocurrencies[self._bip38_key(cryptocurrency.NAME)], network=network
        ).decrypt(encrypted_wif=encrypted_wif, passphrase=passphrase, detail=True)
        # The bip38 package has its own WIF prefixes, which can differ from the ones of HDWallet (e.g. Dogecoin)
        return private_key_to_wif(
            private_key=decrypted["private_key"],
            wif_type=decrypted["wif_type"],
            wif_prefix=cryptocurrency.NETWORKS.get_network(network).WIF_PREFIX
        )

    def __pair_ca_address_type(self, c_addr, c_list, cd_addr, idx):
        if c_list.currentText().lower().startswith("shelley"):
            c_addr.setEnabled(True)
            cd_addr.setEnabled(True)
            c_addr.setCurrentIndex(0)
        else:
            c_addr.setCurrentIndex(-1)
            c_addr.setEnabled(False)
            cd_addr.setEnabled(False)

    def __pair_addr_staking(self, c_addr, staking, cd_addr,idx):
        if c_addr.currentText() == "Payment":
            staking.setEnabled(True)
            cd_addr.setEnabled(True)
        else:
            staking.setText(None)
            staking.setEnabled(False)
            cd_addr.setEnabled(False)

    def _file_locator(self, format):
        if format == 'JSON':  save_as = 'JSON Files (*.json)'
        elif format == 'CSV': save_as = 'CSV Files (*.csv)'
        home_dir = os.path.expanduser("~")
        filename, _ = QFileDialog.getSaveFileName(
            None,
            'Save File',
            os.path.join(home_dir, f'hdwallet.{format.lower()}'),
            save_as
        )

        return filename

    def _save_file(self, format, results):
        """
        Ask for a file and save the results in it, as a JSON list or as CSV with a header.

        :param format: "JSON" or "CSV".
        :param results: The JSON texts, or the (key, value) pairs of the CSV rows.
        """
        if not results:
            self.app.println("WARNING: There are no results to save")
            return

        save_filepath = self._file_locator(format)
        if save_filepath == '':
            return

        try:
            with open(save_filepath, 'w', encoding='utf-8', newline='') as file:
                if format == "CSV":
                    writer = csv.writer(file)
                    writer.writerow([key for key, _ in results[0]])
                    writer.writerows([value for _, value in row] for row in results)
                else:
                    json.dump([json.loads(result) for result in results], file, indent=4, ensure_ascii=False)
        except OSError as e:
            self.app.println(f"ERROR: The file is not saved: {e}")

    def _dumps(self, save=False):
        results = []
        dformat = self.ui.dumpsFormatQComboBox.currentText()
        clear_borders_class(self.errboxes)
        self.error_occurred = False

        def _error(e):
            self.app.println(f"ERROR: {e}")
            self.error_occurred = True
            
            if isinstance(e, DerivationError):  
                update_border_class(self.ui.derivationQGroupBox, "hdwError")
            elif isinstance(e, ExportFormatError):  
                update_border_class(self.ui.dumpsFormatKeysContainerQGroupBox, "hdwError")
            else:
                update_border_class(self.ui.dumpsStackQGroupBox, "hdwError")

        def _collect(result):
            if result is not None:
                results.append(result)

        def _task_ended(): 
            self.ui.dumpsGenerateQPushButton.setEnabled(True)
            self.ui.dumpsSaveAndGenerateQPushButton.setEnabled(True)
            self._update_terminal_state(False, False)

            if save and not self.error_occurred:
                self._save_file(dformat, results)

        self.ui.dumpsGenerateQPushButton.setEnabled(False)
        self.ui.dumpsSaveAndGenerateQPushButton.setEnabled(False)

        mysignals = WorkerSignals()
        job = Worker(self.__dumps, signal=mysignals)
        job.signals = mysignals

        job.signals.interval_output.connect(self.app.println)
        if save:
            job.signals.interval_output.connect(_collect)
            job.signals.interval_finished.connect(_collect)

        job.signals.interval_error.connect(_error)
        job.signals.interval_finished.connect(self.app.println)
        job.signals.interval_error.connect(_task_ended)
        job.signals.interval_finished.connect(_task_ended)

        self._update_terminal_state(True, False)

        QThreadPool.globalInstance().start(job)

    def __dumps(self, signal):
        current_hd = self.ui.dumpsHdQComboBox.currentText()
        dump_from = self.ui.dumpsFromQComboBox.currentText().lower()
        network = self.ui.dumpsNetworkQComboBox.currentText()
        dformat = self.ui.dumpsFormatQComboBox.currentText()
        exclude_include = [p.strip() for p in self.ui.dumpsExcludeOrIncludeQLineEdit.text().split(",")]

        crypto = self.ui.dumpsCryptocurrencyQComboBox.currentText()

        hd_kwargs = {
            "cryptocurrency": CRYPTOCURRENCIES.cryptocurrency(crypto),
            "hd": HDS.hd(current_hd),
            "network": network.lower()
        }

        if current_hd in ('Algorand', 'BIP32', 'BIP44', 'BIP49', 'BIP84', 'BIP86', 'BIP141'):
            hd = self._dump_bips(dump_from, hd_kwargs)
        elif current_hd == 'Cardano':
            hd = self._dump_cardano(dump_from, hd_kwargs)
        elif current_hd == 'Electrum-V1':
            hd = self._dump_ev1(dump_from, hd_kwargs)
        elif current_hd == 'Electrum-V2':
            hd = self._dump_ev2(dump_from, hd_kwargs)
        elif current_hd == 'Monero':
            hd = self._dump_monero(dump_from, hd_kwargs)

        derivation = None
        if self.ui.derivationQGroupBox.isEnabled():
            derivation = self.__dumps_get_derivation(CRYPTOCURRENCIES.cryptocurrency(crypto), hd)

        # A path without ranges is shown with its wallet as one result
        is_combined = settings.get("single_path") and derivation is not None and not any(
            len(level) == 3 and level[0] != level[1] for level in derivation.derivations()
        )

        def drive(*args) -> List[str]:
            def drive_helper(derivations, current_derivation: List[Tuple[int, bool]] = []) -> List[str]:
                if not derivations:

                    derivation_name: str = derivation.name()
                    if derivation_name in [
                        "BIP44", "BIP49", "BIP84", "BIP86"
                    ]:
                        _derivation: IDerivation = DERIVATIONS.derivation(
                            name=derivation_name
                        ).__call__(
                            coin_type=current_derivation[1][0],
                            account=current_derivation[2][0],
                            change=current_derivation[3][0],
                            address=current_derivation[4][0]
                        )
                    elif derivation_name == "CIP1852":
                        _derivation: IDerivation = DERIVATIONS.derivation(
                            name=derivation_name
                        ).__call__(
                            coin_type=current_derivation[1][0],
                            account=current_derivation[2][0],
                            role=current_derivation[3][0],
                            address=current_derivation[4][0]
                        )
                    elif derivation_name == 'Electrum':
                        _derivation: IDerivation = DERIVATIONS.derivation(
                            name=derivation_name
                        ).__call__(
                            change=current_derivation[0][0],
                            address=current_derivation[1][0]
                        )
                    elif derivation_name == "Monero":
                        _derivation: IDerivation = DERIVATIONS.derivation(
                            name=derivation_name
                        ).__call__(
                            minor=current_derivation[0][0],
                            major=current_derivation[1][0]
                        )
                    elif derivation_name == "HDW":
                        _derivation: IDerivation = DERIVATIONS.derivation(
                            name=derivation_name
                        ).__call__(
                            account=current_derivation[0][0],
                            ecc=current_derivation[1][0],
                            address=current_derivation[2][0]
                        )
                    else:
                        _derivation: IDerivation = DERIVATIONS.derivation(
                            name=derivation_name
                        ).__call__(
                            path="m/" + "/".join(
                                [str(item[0]) + "'" if item[1] else str(item[0]) for item in current_derivation]
                            )
                        )


                    hd.update_derivation(
                        derivation=_derivation
                    )


                    csv_data: List[Tuple[str, str]] = []

                    if dformat == "CSV":
                        dump = hd.dump(exclude={"root"})

                        try:
                            for key in [keys.split(":") for keys in exclude_include]:
                                if len(key) == 2:
                                    csv_data.append((":".join(key), dump[key[0]][key[1]]))
                                else:
                                    csv_data.append((key[0], dump[key[0]]))
                            out = csv_data

                        except KeyError as e:
                            raise ExportFormatError(f"Unknown key {e}")

                    else:
                        dump = hd.dump(exclude=set(exclude_include) if is_combined else {'root', *exclude_include})
                        out = json.dumps(dump, indent=4, ensure_ascii=False)

                    signal.interval_output.emit(out)
                    
                    if (hd_kwargs["cryptocurrency"].ECC.NAME != "SLIP10-Secp256k1" and SLIP10_SECP256K1_CONST.USE == "coincurve") or dformat == "JSON":
                        time.sleep(0.03)
                    return [_derivation.path()]

                path: List[str] = []
                if len(derivations[0]) == 3:
                    for value in range(derivations[0][0], derivations[0][1] + 1):
                        if self.terminal_cancelled:
                           break
                        path += drive_helper(
                            derivations[1:], current_derivation + [(value, derivations[0][2])]
                        )
                else:
                    path += drive_helper(
                        derivations[1:], current_derivation + [derivations[0]]
                    )
                return path

            return drive_helper(args)

        if dformat == "CSV":
            if derivation is None:
                return None
            drive(*derivation.derivations())

        else:
            if derivation != None:                
                if "root" not in exclude_include and not is_combined:
                    root = json.dumps(hd.dump(exclude={"derivation", *exclude_include}), indent=4, ensure_ascii=False)
                    
                    signal.interval_output.emit(root)

                drive(*derivation.derivations())
            else:
                return json.dumps(hd.dump(exclude=set(exclude_include)), indent=4, ensure_ascii=False)

        return None


    def __selected_dervation_name(self):
        current_widget = self.ui.derivationsQStackedWidget.currentWidget().objectName()
        for name, data in self.derivation_tab.items():
            if data["widget"] == current_widget:
                return name
        return None

    def __dumps_get_derivation(self, crypto, hd):
        current_tab = self.__selected_dervation_name()

        if current_tab == "Custom":
            return CustomDerivation(
                path=self.ui.customPathQLineEdit.text()
            )
        elif current_tab == "BIP44":
            return BIP44Derivation(
                coin_type=crypto.COIN_TYPE,
                account=self.ui.bip44AccountQLineEdit.text(),
                change=f"{self.ui.bip44ChangeQComboBox.currentText().lower()}-chain",
                address=self.ui.bip44AddressQLineEdit.text()
            )
        elif current_tab == "BIP49":
            return BIP49Derivation(
                coin_type=crypto.COIN_TYPE,
                account=self.ui.bip49AccountQLineEdit.text(),
                change=f"{self.ui.bip49ChangeQComboBox.currentText().lower()}-chain",
                address=self.ui.bip49AddressQLineEdit.text()
            )
        elif current_tab == "BIP84":
            return BIP84Derivation(
                coin_type=crypto.COIN_TYPE,
                account=self.ui.bip84AccountQLineEdit.text(),
                change=f"{self.ui.bip84ChangeQComboBox.currentText().lower()}-chain",
                address=self.ui.bip84AddressQLineEdit.text()
            )
        elif current_tab == "BIP86":
            return BIP86Derivation(
                coin_type=crypto.COIN_TYPE,
                account=self.ui.bip86AccountQLineEdit.text(),
                change=f"{self.ui.bip86ChangeQComboBox.currentText().lower()}-chain",
                address=self.ui.bip86AddressQLineEdit.text()
            )
        elif current_tab == "CIP1852":
            role = self.ui.cip1852ChangeQComboBox.currentText().lower()
            postfix = "key" if role == "staking" else "chain"
            return CIP1852Derivation(
                coin_type=crypto.COIN_TYPE,
                account=self.ui.cip1852AccountQLineEdit.text(),
                role=f"{role}-{postfix}",
                address=self.ui.cip1852AddressQLineEdit.text()
            )

        elif current_tab == "Electrum":
            return ElectrumDerivation(
                change=self.ui.electrumChangeQLineEdit.text(),
                address=self.ui.electrumAddressQLineEdit.text(),
            )

        elif current_tab == "Monero":
            return MoneroDerivation(
                minor=self.ui.moneroMinorQLineEdit.text(),
                major=self.ui.moneroMajorQLineEdit.text()
            )

        elif current_tab == "HDW":
            return HDWDerivation(
                account=self.ui.hdwAccountQLineEdit.text(),
                ecc=self.ui.hdwEccQLineEdit.text(),
                address=self.ui.hdwAddressQLineEdit.text()
            )

        elif current_tab == "LNURL-Auth":
            domain = self.ui.lnurlAuthDomainQLineEdit.text().strip()
            if not re.fullmatch(r"[^\s/:@?#]+", domain):
                raise DerivationError("Domain must be the domain name of the service only, e.g. site.com")
            hd.update_derivation(derivation=LNURLAuthDerivation())
            hashing_key = hd.private_key()
            hd.clean_derivation()
            return LNURLAuthDerivation(hashing_key=hashing_key, domain=domain)

    def _dump_bips(self, dump_from, hd_kwargs):
        if dump_from == "entropy":
            hd_kwargs["language"] = self.ui.bipFromEntropyLanguageQComboBox.currentText().lower()
            hd_kwargs["passphrase"] = self.ui.bipFromEntropyPassphraseQLineEdit.text()
            hd_kwargs["public_key_type"] = self.ui.bipFromEntropyPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromEntropySemanticsQComboBox.currentText().lower()
            
            entropy_class = ENTROPIES.entropy(self.ui.bipFromEntropyClientQComboBox.currentText())
            
            return HDWallet(**hd_kwargs).from_entropy(
                entropy_class(
                    entropy=self._validate_and_get("Entropy", self.ui.bipFromEntropyGenerateQLineEdit)
                )
            )
        elif dump_from == "mnemonic":
            hd_kwargs["passphrase"] = self.ui.bipFromMnemonicPassphraseQLineEdit.text()
            hd_kwargs["public_key_type"] = self.ui.bipFromMnemonicPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromMnemonicSemanticsQComboBox.currentText().lower()

            mnemonic_class = MNEMONICS.mnemonic(self.ui.bipFromMnemonicClientQComboBox.currentText())

            return HDWallet(**hd_kwargs).from_mnemonic(
                mnemonic_class(
                    mnemonic=self._validate_and_get("Mnemonic", self.ui.bipFromMnemonicQLineEdit)
                )
            )
        elif dump_from == "private key":
            hd_kwargs["public_key_type"] = self.ui.bipFromPrivateKeyPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromPrivateKeySemanticsQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_private_key(
                private_key=self._validate_and_get("Private Key", self.ui.bipFromPrivateKeyQLineEdit)
            )
        elif dump_from == "public key":
            hd_kwargs["public_key_type"] = self.ui.bipFromPublicKeyPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromPublicKeySemanticsQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_public_key(
                public_key=self._validate_and_get("Public Key", self.ui.bipFromPublicKeyQLineEdit)
            )
        elif dump_from == "seed":
            hd_kwargs["public_key_type"] = self.ui.bipFromSeedPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromSeedSemanticsQComboBox.currentText().lower()

            seed_class = SEEDS.seed(self.ui.bipFromSeedClientQComboBox.currentText())

            return HDWallet(**hd_kwargs).from_seed(
                seed_class(
                    seed=self._validate_and_get("Seed", self.ui.bipFromSeedsQLineEdit)
                )
            )
        elif dump_from == "wif":
            hd_kwargs["public_key_type"] = self.ui.bipFromWIFPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromWIFSemanticsQComboBox.currentText().lower()
            wif = self._validate_and_get("WIF", self.ui.bipFromWIFQLineEdit)

            if self.ui.bipFromWIFBIP38PassphraseQCheckBox.isChecked():
                wif = self._decrypt_bip38(
                    encrypted_wif=wif,
                    passphrase=self.ui.bipFromWIFBIP38PassphraseQLineEdit.text(),
                    cryptocurrency=hd_kwargs["cryptocurrency"],
                    network=hd_kwargs["network"]
                )

            return HDWallet(**hd_kwargs).from_wif(
                wif=wif
            )
        elif dump_from == "xprivate key":
            hd_kwargs["public_key_type"] = self.ui.bipFromXPrivateKeyPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromXPrivateKeySemanticsQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_xprivate_key(
                xprivate_key=self._validate_and_get("XPrivate Key", self.ui.bipFromXPrivateKeyQLineEdit),
                strict=self.ui.bipFromXPrivateKeyStrictQCheckBox.isChecked()
            )
        elif dump_from == "xpublic key":
            hd_kwargs["public_key_type"] = self.ui.bipFromXPublicKeyPublicKeyTypeQComboBox.currentText().lower()
            hd_kwargs["semantic"] = self.ui.bipFromXPublicKeySemanticsQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_xpublic_key(
                xpublic_key=self._validate_and_get("XPublic Key", self.ui.bipFromXPublicKeyQLineEdit),
                strict=self.ui.bipFromXPublicKeyStrictQCheckBox.isChecked()
            )

    def _dump_cardano(self, dump_from, hd_kwargs):
        if dump_from == "entropy":
            hd_kwargs["language"] = self.ui.cardanoFromEntropyLanguageQComboBox.currentText().lower()
            hd_kwargs["passphrase"] = self.ui.cardanoFromEntropyPassphraseQLineEdit.text()
            hd_kwargs["cardano_type"] = self.ui.cardanoFromEntropyCardanoTypeQComboBox.currentText().lower()
            hd_kwargs["address_type"] = self.ui.cardanoFromEntropyAddressTypeQComboBox.currentText().lower()
            hd_kwargs["staking_public_key"] =  self._validate_and_get("Staking Public Key", self.ui.cardanoFromEntropyStakingQLineEdit)
            return HDWallet(**hd_kwargs).from_entropy(
                BIP39Entropy(
                    entropy=self._validate_and_get("Entropy", self.ui.cardanoFromEntropyGenerateQLineEdit)
                )
            )
        elif dump_from == "mnemonic":
            hd_kwargs["passphrase"] = self.ui.cardanoFromMnemonicPassphraseQLineEdit.text()
            hd_kwargs["cardano_type"] = self.ui.cardanoFromMnemonicCardanoTypeQComboBox.currentText().lower()
            hd_kwargs["address_type"] = self.ui.cardanoFromMnemonicAddressTypeQComboBox.currentText().lower()
            hd_kwargs["staking_public_key"] = self._validate_and_get("Staking Public Key", self.ui.cardanoFromMnemonicStakingQLineEdit)
            return HDWallet(**hd_kwargs).from_mnemonic(
                BIP39Mnemonic(
                    mnemonic=self._validate_and_get("Mnemonic", self.ui.cardanoFromMnemonicGenerateQLineEdit)
                )
            )
        elif dump_from == "private key":
            hd_kwargs["cardano_type"] = self.ui.cardanoFromPrivateKeyCardanoTypeQComboBox.currentText().lower()
            hd_kwargs["address_type"] = self.ui.cardanoFromPrivateKeyAddressTypeQComboBox.currentText().lower()
            hd_kwargs["staking_public_key"] = self._validate_and_get("Staking Public Key", self.ui.cardanoFromPrivateKeyStakingQLineEdit)
            return HDWallet(**hd_kwargs).from_private_key(
                private_key=self._validate_and_get("Private Key", self.ui.cardanoFromPrivateKeyQLineEdit)
            )
        elif dump_from == "public key":
            hd_kwargs["cardano_type"] = self.ui.cardanoFromPublicKeyCardanoTypeQComboBox.currentText().lower()
            hd_kwargs["address_type"] = self.ui.cardanoFromPublicKeyAddressTypeQComboBox.currentText().lower()
            hd_kwargs["staking_public_key"] = self._validate_and_get("Staking Public Key", self.ui.cardanoFromPublicKeyStakingQLineEdit)
            return HDWallet(**hd_kwargs).from_public_key(
                public_key=self._validate_and_get("Public Key", self.ui.cardanoFromPublicKeyQLineEdit)
            )
        elif dump_from == "seed":
            hd_kwargs["passphrase"] = self.ui.cardanoFromSeedPassphraseQLineEdit.text()
            hd_kwargs["cardano_type"] = self.ui.cardanoFromSeedCardanoTypeQComboBox.currentText().lower()
            hd_kwargs["address_type"] = self.ui.cardanoFromSeedAddressTypeQComboBox.currentText().lower()
            hd_kwargs["staking_public_key"] = self._validate_and_get("Staking Public Key", self.ui.cardanoFromSeedStakingQLineEdit)
            return HDWallet(**hd_kwargs).from_seed(
                CardanoSeed(
                    seed=self._validate_and_get("Seed", self.ui.cardanoFromSeedQLineEdit)
                )
            )
        elif dump_from == "xprivate key":
            hd_kwargs["cardano_type"] = self.ui.cardanoFromXPrivateKeyCardanoTypeQComboBox.currentText().lower()
            hd_kwargs["address_type"] = self.ui.cardanoFromXPrivateKeyAddressTypeQComboBox.currentText().lower()
            hd_kwargs["staking_public_key"] = self._validate_and_get("Staking Public Key", self.ui.cardanoFromXPrivateKeyStakingQLineEdit)
            return HDWallet(**hd_kwargs).from_xprivate_key(
                xprivate_key=self._validate_and_get("XPrivate Key", self.ui.cardanoFromXPrivateKeyQLineEdit),
                strict=self.ui.cardanoFromXPrivateKeyStrictQCheckBox.isChecked()
            )
        elif dump_from == "xpublic key":
            hd_kwargs["cardano_type"] = self.ui.cardanoFromXPublicKeyCardanoTypeQComboBox.currentText().lower()
            hd_kwargs["address_type"] = self.ui.cardanoFromXPublicKeyAddressTypeQComboBox.currentText().lower()
            hd_kwargs["staking_public_key"] = self._validate_and_get("Staking Public Key", self.ui.cardanoFromXPublicKeyStakingQLineEdit)
            return HDWallet(**hd_kwargs).from_xpublic_key(
                xpublic_key=self._validate_and_get("XPublic", self.ui.cardanoFromXPublicKeyQLineEdit),
                strict=self.ui.cardanoFromXPublicKeyStrictQCheckBox.isChecked()
            )

    def _dump_ev1(self, dump_from, hd_kwargs):
        if dump_from == "entropy":
            hd_kwargs["language"] = self.ui.electrumV1FromEntropyLanguageQComboBox.currentText().lower()
            hd_kwargs["public_key_type"] = self.ui.electrumV1FromEntropyPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_entropy(
                ElectrumV1Entropy(
                    entropy=self._validate_and_get("Entropy", self.ui.electrumV1FromEntropyQLineEdit)
                )
            )
        elif dump_from == "mnemonic":
            hd_kwargs["public_key_type"] = self.ui.electrumV1FromMnemonicPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_mnemonic(
                ElectrumV1Mnemonic(
                    mnemonic=self._validate_and_get("Mnemonic", self.ui.electrumV1FromMnemonicGenerateQLineEdit)
                )
            )

        elif dump_from == "private key":
            hd_kwargs["public_key_type"] = self.ui.electrumV1FromPrivateKeyPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_private_key(
                private_key=self._validate_and_get("Private Key", self.ui.electrumV1FromPrivateKeyQLineEdit)
            )
        elif dump_from == "public key":
            hd_kwargs["public_key_type"] = self.ui.electrumV1FromPublicKeyPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_public_key(
                public_key=self._validate_and_get("Public Key", self.ui.electrumV1FromPublicKeyQLineEdit)
            )
        elif dump_from == "seed":
            hd_kwargs["public_key_type"] = self.ui.electrumV1FromSeedPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_seed(
                ElectrumV1Seed(
                    seed=self._validate_and_get("Seed", self.ui.electrumV1FromSeedQLineEdit)
                )
            )
        elif dump_from == "wif":
            hd_kwargs["public_key_type"] = self.ui.electrumV1FromWIFPublicKeyTypeQComboBox.currentText().lower()
            wif = self._validate_and_get("WIF", self.ui.electrumV1FromWIFQLineEdit)

            if self.ui.electrumV1FromWIFBIP38PassphraseQCheckBox.isChecked():
                wif = self._decrypt_bip38(
                    encrypted_wif=wif,
                    passphrase=self.ui.electrumV1FromWIFBIP38PassphraseQLineEdit.text(),
                    cryptocurrency=hd_kwargs["cryptocurrency"],
                    network=hd_kwargs["network"]
                )

            return HDWallet(**hd_kwargs).from_wif(
                wif=wif
            )

    def _dump_ev2(self, dump_from, hd_kwargs):
        if dump_from == "entropy":
            hd_kwargs["mode"] = self.ui.electrumV2FromEntropyModeQComboBox.currentText().lower()
            hd_kwargs["mnemonic_type"] = self.ui.electrumV2FromEntropyMnemonicTypeQComboBox.currentText().lower()
            hd_kwargs["legacy"] = self.ui.electrumV2FromEntropyLegacyQCheckBox.isChecked()
            hd_kwargs["language"] = self.ui.electrumV2FromEntropyLanguageQComboBox.currentText().lower()
            hd_kwargs["public_key_type"] = self.ui.electrumV2FromEntropyPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_entropy(
                ElectrumV2Entropy(
                    entropy=self._validate_and_get("Entropy", self.ui.electrumV2FromEntropyGenerateQLineEdit)
                )
            )

        elif dump_from == "mnemonic":
            mnemonic_type = self.ui.electrumV2FromMnemonicMnemonicTypeQComboBox.currentText().lower()
            hd_kwargs["mode"] = self.ui.electrumV2FromMnemonicModeQComboBox.currentText().lower()
            hd_kwargs["mnemonic_type"] = mnemonic_type
            hd_kwargs["legacy"] = self.ui.electrumV2FromMnemonicLegacyQCheckBox.isChecked()
            hd_kwargs["public_key_type"] = self.ui.electrumV2FromMnemonicPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_mnemonic(
                ElectrumV2Mnemonic(
                    mnemonic=self._validate_and_get("Mnemonic", self.ui.electrumV2FromMnemonicGenerateQLineEdit),
                    mnemonic_type=mnemonic_type,
                    legacy=hd_kwargs["legacy"]
                )
            )

        elif dump_from == "seed":
            hd_kwargs["mode"] = self.ui.electrumV2FromSeedModeQComboBox.currentText().lower()
            hd_kwargs["public_key_type"] = self.ui.electrumV2FromSeedPublicKeyTypeQComboBox.currentText().lower()
            return HDWallet(**hd_kwargs).from_seed(
                ElectrumV2Seed(
                    seed=self._validate_and_get("Seed", self.ui.electrumV2FromSeedsQLineEdit)
                )
            )

    def _dump_monero(self, dump_from, hd_kwargs):
        if dump_from == "entropy":
            hd_kwargs["language"] = self.ui.moneroFromEntropyLanguageQComboBox.currentText().lower()
            hd_kwargs["payment_id"] = self._validate_and_get("Payment ID", self.ui.moneroFromEntropyPaymentIDQLineEdit).lower()
            return HDWallet(**hd_kwargs).from_entropy(
                MoneroEntropy(
                    entropy=self._validate_and_get("Entropy", self.ui.moneroFromEntropyQLineEdit)
                )
            )

        elif dump_from == "mnemonic":
            hd_kwargs["payment_id"] = self._validate_and_get("Payment ID", self.ui.moneroFromMnemonicPaymentIDQLineEdit).lower()
            return HDWallet(**hd_kwargs).from_mnemonic(
                MoneroMnemonic(
                    mnemonic=self._validate_and_get("Mnemonic", self.ui.moneroFromMnemonicQLineEdit)
                )
            )

        elif dump_from == "private key":
            hd_kwargs["payment_id"] = self._validate_and_get("Payment ID", self.ui.moneroFromPrivateKeyPaymentIDQLineEdit).lower()
            return HDWallet(**hd_kwargs).from_private_key(
                private_key=self._validate_and_get("Private Key", self.ui.moneroFromPrivateKeyQLineEdit).lower()
            )

        elif dump_from == "seed":
            hd_kwargs["payment_id"] = self._validate_and_get("Payment ID", self.ui.moneroFromSeedPaymentIDQLineEdit).lower()
            return HDWallet(**hd_kwargs).from_seed(
                MoneroSeed(
                    seed=self._validate_and_get("Seed", self.ui.moneroFromSeedQLineEdit)
                )
            )

        elif dump_from == "spend private key":
            hd_kwargs["payment_id"] = self._validate_and_get("Payment ID", self.ui.moneroFromSpendPrivateKeyPaymentIDQLineEdit).lower()
            return HDWallet(**hd_kwargs).from_spend_private_key(
                spend_private_key=self._validate_and_get("Spend Private Key", self.ui.moneroFromSpendPrivateKeyQLineEdit).lower()
            )

        elif dump_from == "watch only":
            hd_kwargs["payment_id"] = self._validate_and_get("Payment ID", self.ui.moneroFromWatchOnlyPaymentIDQLineEdit).lower()
            return HDWallet(**hd_kwargs).from_watch_only(
                view_private_key=self._validate_and_get("View Private Key", self.ui.moneroFromWatchOnlyViewPrivateKeyQLIneEdit),
                spend_public_key=self._validate_and_get("Spend Public Key", self.ui.moneroFromWatchOnlySpendPublicKeyQLineEdit)
            )

    def _dumps_crypto_change(self):

        crypto = self.ui.dumpsCryptocurrencyQComboBox.currentText()
        if crypto == '':
            return None

        crypto_obj = CRYPTOCURRENCIES.cryptocurrency(crypto)

        self.ui.dumpsHdQComboBox.clear()
        self.ui.dumpsHdQComboBox.addItems(crypto_obj.HDS.get_hds())
        self.ui.dumpsHdQComboBox.setCurrentText(crypto_obj.DEFAULT_HD)

        nets = [i.title() for i in crypto_obj.NETWORKS.get_networks()]
        self.ui.dumpsNetworkQComboBox.clear()
        self.ui.dumpsNetworkQComboBox.addItems(nets)
        self.ui.dumpsNetworkQComboBox.setCurrentText("Mainnet")
        self.ui.hdwEccQLineEdit.setText(crypto_obj.ECC.NAME)

        coin_typs_derviation = [
            self.ui.bip44CoinTypeQLineEdit,
            self.ui.bip49CoinTypeQLineEdit,
            self.ui.bip84CoinTypeQLineEdit,
            self.ui.bip86CoinTypeQLineEdit,
            self.ui.cip1852CoinTypeQLineEdit
        ]

        is_bip38_supported = (
            crypto_obj.SUPPORT_BIP38 and self._bip38_key(crypto_obj.NAME) in self.bip38_cryptocurrencies
        )

        self.ui.bipFromWIFBIP38PassphraseQCheckBox.setChecked(False)
        self.ui.bipFromWIFBIP38PassphraseQCheckBox.setEnabled(is_bip38_supported)
        self.ui.electrumV1FromWIFBIP38PassphraseQCheckBox.setChecked(False)
        self.ui.electrumV1FromWIFBIP38PassphraseQCheckBox.setEnabled(is_bip38_supported)
        
        for c in coin_typs_derviation: c.setText(str(crypto_obj.COIN_TYPE))

        # BIP32 opens the Custom tab, which needs the path that wallets of the cryptocurrency use
        if crypto_obj.DEFAULT_HD == "BIP32":
            self.crypto_path = crypto_obj.DEFAULT_PATH
            self.ui.customClientQComboBox.setCurrentText("Custom")
            self.ui.customPathQLineEdit.setText(self.crypto_path)
        elif self.ui.customPathQLineEdit.text() == self.crypto_path:
            self.ui.customPathQLineEdit.setText(self.DEFAULT_CUSTOM_PATH)

        mnemonics = crypto_obj.MNEMONICS.get_mnemonics()
        clients = [client for client in ("Algorand", "BIP39", "SLIP39") if client in mnemonics]
        for combo_box, container in self.bip_client_combo_boxes:
            combo_box.clear()
            combo_box.addItems(clients)
            combo_box.setCurrentIndex(0)
            container.setEnabled(len(clients) > 1)

    def _dump_format_changed(self, export_format):
        if export_format == "CSV":
            self.ui.dumpsExcludeOrIncludeQLabel.setText("Include")
            self.__default_csv_include()
        else:
            self.ui.dumpsExcludeOrIncludeQLabel.setText("Exclude")
            self.ui.dumpsExcludeOrIncludeQLineEdit.setText("root")


    def __default_csv_include(self):
        crypto = self.ui.dumpsCryptocurrencyQComboBox.currentText()
        hd = self.ui.dumpsHdQComboBox.currentText()
        tmp_cryptocurrency = CRYPTOCURRENCIES.cryptocurrency(crypto)

        if hd == "BIP32" and len(tmp_cryptocurrency.ADDRESSES.get_addresses()) == 1:
            # Single-address cryptocurrencies (e.g. Bismuth) dump "address", not "addresses"
            _include: str = "at:path,address,public_key,wif"
        elif hd == "BIP32":
            _include: str = "at:path,addresses:p2pkh,public_key,wif"
        elif hd in [
            "BIP44", "BIP49", "BIP84", "BIP86", "BIP141"
        ]:
            _include: str = "at:path,address,public_key,wif"
        elif hd in [
            "Algorand", "Cardano"
        ]:
            _include: str = "at:path,address,public_key,private_key"
        elif hd in [
            "Electrum-V1", "Electrum-V2"
        ]:
            _include: str = "at:change,at:address,address,public_key,wif"
        elif hd == "Monero":
            _include: str = "at:minor,at:major,sub_address"
        else:
            _include = None


        tmp_addresses = [
            "Algorand", "Aptos", "Avalanche", "Cosmos", "EOS", "Ergo", "Ethereum", "Filecoin", "Harmony", "Icon", "Injective", "Internet-Computer",
            "MultiversX",
            "Nano", "Near", "Neo", "OKT-Chain", "Polkadot", "Ripple", "Solana", "Stellar", "Sui", "Tezos", "Tron", "XinFin", "Zilliqa"
        ]
        if crypto in ("Bitcoin-Cash", "Bitcoin-Cash-SLP", "eCash"):
            _include: str = "at:path,addresses:legacy-p2pkh,public_key,wif"
        elif any([address in tmp_addresses for address in tmp_cryptocurrency.ADDRESSES.get_addresses()]):
            _include: str = "at:path,address,public_key,private_key"

        if crypto == "Avalanche":
            _include: str = "at:path,addresses:p-chain,public_key,wif"
        elif crypto == "Tezos":  # Tezos dumps tz1/tz2/tz3 under "addresses"
            _include: str = "at:path,addresses:tz1,public_key,private_key"
        elif crypto == "The-Open-Network":  # TON dumps v4r2/v5r1 wallet versions under "addresses"
            _include: str = "at:path,addresses:v4r2,public_key,private_key"
        elif crypto == "Internet-Computer":  # ICP dumps account-id/principal under "addresses"
            _include: str = "at:path,addresses:account-id,public_key,wif"
        elif crypto == "Binance":
            _include: str = "at:path,addresses:chain,public_key,wif"


        self.ui.dumpsExcludeOrIncludeQLineEdit.setText(_include)


    def _dump_hd_changed(self):
        current_hd = self.ui.dumpsHdQComboBox.currentText()
        crypto = CRYPTOCURRENCIES.cryptocurrency(self.ui.dumpsCryptocurrencyQComboBox.currentText())

        if current_hd == "":
            return None

        current_hd_widget = self.stack_hd_widgets[current_hd]
        self.app.change_page("hdQStackedWidget", current_hd_widget)

        keys = []

        for key in self.stack_from_widgets[current_hd_widget]:
            if key == "StackWidget":
                continue
            if current_hd in {"BIP44", "BIP49", "BIP84", "BIP86"} and key.lower() == "xpublic key":
                continue
            if current_hd == "Algorand" and key.lower() == "wif":
                continue

            keys.append(key)

        self.ui.dumpsFromQComboBox.clear()
        self.ui.dumpsFromQComboBox.addItems(sorted(keys))
        self.ui.dumpsFromQComboBox.setCurrentText("Mnemonic")

        self.script_semantics = {
            "dogecoin": "Dogecoin",
            "p2wpkh-in-p2sh": "P2WPKH-In-P2SH",
            "p2wsh-in-p2sh": "P2WSH-In-P2SH"
        }

        self.allowed_bip141_semantics = ["p2wpkh", "p2wpkh-in-p2sh", "p2wsh", "p2wsh-in-p2sh"]


        versions = [
            self.script_semantics.get(v, v.upper())
            for v in crypto.SEMANTICS
            if current_hd != "BIP141" or v in self.allowed_bip141_semantics
        ]

        if "BIP141" == current_hd:
            default_version = "P2WPKH"
        elif crypto.DEFAULT_SEMANTIC is None:  # e.g. Monero has no script semantics
            default_version = ""
        else:
            default_version = self.script_semantics.get(crypto.DEFAULT_SEMANTIC, crypto.DEFAULT_SEMANTIC.upper())


        for semantic_combo in self.bips_sematic_combos:
            semantic_combo.clear()
            semantic_combo.addItems(versions)
            semantic_combo.setCurrentText(default_version)


        if self.ui.dumpsFormatQComboBox.currentText() == "CSV":
            self.__default_csv_include()
        else:
            self.ui.dumpsExcludeOrIncludeQLineEdit.setText("root")
 

    def __filter_derivation_tab(self, names):
        first_name = None
        for name, data in self.derivation_tab.items():
            if name in names:
                data["button"].setEnabled(True)
                if not first_name:
                    first_name = name
            else:
                data["button"].setEnabled(False)
        self.derivation_tab[first_name]["button"].click()

    def _dump_from_changed(self):
        clear_borders_class(self.errboxes)
        dump_from = self.ui.dumpsFromQComboBox.currentText()
        if dump_from == '':
            return None

        current_hd = self.ui.dumpsHdQComboBox.currentText()

        current_hd_widget = self.stack_hd_widgets[current_hd]
        current_from_stack = self.stack_from_widgets[current_hd_widget]["StackWidget"]
        current_from_widget = self.stack_from_widgets[current_hd_widget][dump_from]

        self.app.change_page(current_from_stack, current_from_widget)

        is_drived = dump_from not in self.hd_undrivable_methods[current_hd]
        
        self.ui.derivationQGroupBox.setEnabled(is_drived)
        self.ui.dumpsformatQFrame.setEnabled(is_drived)

        self.bip141_semantic_frames = [
            self.ui.bipFromPrivateKeySemanticsQFrame,
            self.ui.bipFromPublicKeySemanticsQFrame,
            self.ui.bipFromWIFSemanticsQFrame
        ]

        is_bip141 = current_hd == "BIP141"

        for semantic_frame in self.bip141_semantic_frames: 
            semantic_frame.setEnabled(is_bip141)

        if not is_drived:
            self.ui.dumpsFormatQComboBox.setCurrentText("JSON")

        if is_drived:
            key = current_hd
            if dump_from.lower() == "xpublic key":
                if current_hd == "BIP32":
                    key = 'BIP32XPUB'
                elif current_hd == "Algorand":
                    key = 'AlgorandXPUB'
                elif current_hd == "Cardano":
                    key = 'CardanoXPUB'
            names = self.hd_allowed_derivation[key]
            crypto = CRYPTOCURRENCIES.cryptocurrency(self.ui.dumpsCryptocurrencyQComboBox.currentText())
            if crypto.NAME == Polkadot.NAME:  # The other derivations are not fully hardened, no wallet restores them
                names = ["Custom"]
            elif crypto.ECC.NAME != "SLIP10-Secp256k1":
                names = [name for name in names if name != "LNURL-Auth"]
            self.__filter_derivation_tab(names)

    def derivation_tab_changed(self, page_name: str, qPushButton: QPushButton) -> None:
        widget = self.ui.derivationTabButtonsContainerQFrame
        self.app.tab_changed("derivationsQStackedWidget", page_name, qPushButton, widget)

    def _custom_path_client_changed(self):
        path = self.custom_paths[self.ui.customClientQComboBox.currentText()]
        
        if path != None:
            self.ui.customPathQLineEdit.setText(path)

        self.ui.customPathQFrame.setEnabled(path == None)

    def _bip38_toggled(self, chkbox, passphrase, lable, passphrase_frame):
        chkbox_state = chkbox.isChecked()
        passphrase.setText(None)
        passphrase.setEnabled(chkbox_state)
        passphrase_frame.setEnabled(chkbox_state)

        if chkbox_state:
            lable.setText("Encrypted Wallet Import Format")
        else:
            lable.setText("Wallet Import Format")

    def _update_terminal_state(self, stop_btn_enable, terminal_cancelled):
        self.ui.stopTerminalQPushButton.setEnabled(stop_btn_enable)
        self.terminal_cancelled = terminal_cancelled

    def _validate_and_get(self, rule_name, line_edit):
        out = line_edit.text();
        rule = self.validation_rules.get(rule_name, {})

        is_required = rule.get("required", True);

        min_len = rule.get("min_length")
        max_len = rule.get("max_length")
        pattern = rule.get("pattern")

        if out == "" and line_edit.isEnabled() and is_required:
            raise Error(f"{rule_name} is required")
        elif min_len != None and min_len > len(out):
            raise Error(f"{rule_name} must be at least {min_len} characters long")
        elif max_len != None and max_len < len(out):
            raise Error(f"{rule_name} must be no more than {max_len} characters long")
        elif pattern != None and not re.match(pattern, out):
            raise Error(f"Invalid {rule_name.lower()} data")  

        return out

class ExportFormatError(Exception):
    pass