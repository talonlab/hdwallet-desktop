# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'donationsXuevSI.ui'
##
## Created by: Qt User Interface Compiler version 6.5.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QHBoxLayout,
    QLabel, QPushButton, QSizePolicy, QSpacerItem,
    QVBoxLayout, QWidget)

class Ui_Form(object):
    def setupUi(self, Form):
        if not Form.objectName():
            Form.setObjectName(u"Form")
        Form.resize(512, 414)
        self.FormVLayout = QVBoxLayout(Form)
        self.FormVLayout.setSpacing(0)
        self.FormVLayout.setObjectName(u"FormVLayout")
        self.FormVLayout.setContentsMargins(0, 5, 0, 0)
        self.donationsNavbarQFrame = QFrame(Form)
        self.donationsNavbarQFrame.setObjectName(u"donationsNavbarQFrame")
        self.donationsNavbarQFrameHLayout = QHBoxLayout(self.donationsNavbarQFrame)
        self.donationsNavbarQFrameHLayout.setSpacing(10)
        self.donationsNavbarQFrameHLayout.setObjectName(u"donationsNavbarQFrameHLayout")
        self.donationsNavbarQFrameHLayout.setContentsMargins(10, 0, 0, 0)
        self.donationsQLabel = QLabel(self.donationsNavbarQFrame)
        self.donationsQLabel.setObjectName(u"donationsQLabel")

        self.donationsNavbarQFrameHLayout.addWidget(self.donationsQLabel)

        self.donationsNavbarQFrameHSpacer = QSpacerItem(40, 20, QSizePolicy.Expanding, QSizePolicy.Minimum)

        self.donationsNavbarQFrameHLayout.addItem(self.donationsNavbarQFrameHSpacer)

        self.donationsQPushButtonContainerQFrame = QFrame(self.donationsNavbarQFrame)
        self.donationsQPushButtonContainerQFrame.setObjectName(u"donationsQPushButtonContainerQFrame")
        self.donationsQPushButtonContainerQFrame.setFrameShape(QFrame.StyledPanel)
        self.donationsQPushButtonContainerQFrame.setFrameShadow(QFrame.Raised)
        self.donationsQPushButtonContainerQFrameHLayout = QHBoxLayout(self.donationsQPushButtonContainerQFrame)
        self.donationsQPushButtonContainerQFrameHLayout.setSpacing(0)
        self.donationsQPushButtonContainerQFrameHLayout.setObjectName(u"donationsQPushButtonContainerQFrameHLayout")
        self.donationsQPushButtonContainerQFrameHLayout.setContentsMargins(0, 0, 0, 0)

        self.donationsNavbarQFrameHLayout.addWidget(self.donationsQPushButtonContainerQFrame)

        self.closeModalButtonQFrame = QFrame(self.donationsNavbarQFrame)
        self.closeModalButtonQFrame.setObjectName(u"closeModalButtonQFrame")
        self.closeModalButtonQFrame.setMinimumSize(QSize(35, 25))
        self.closeModalButtonQFrame.setMaximumSize(QSize(35, 25))
        self.closeModalButtonQFrame.setFrameShape(QFrame.StyledPanel)
        self.closeModalButtonQFrame.setFrameShadow(QFrame.Raised)
        self.closeModalButtonQFrameVLayout = QVBoxLayout(self.closeModalButtonQFrame)
        self.closeModalButtonQFrameVLayout.setSpacing(0)
        self.closeModalButtonQFrameVLayout.setObjectName(u"closeModalButtonQFrameVLayout")
        self.closeModalButtonQFrameVLayout.setContentsMargins(0, 0, 0, 0)

        self.donationsNavbarQFrameHLayout.addWidget(self.closeModalButtonQFrame)


        self.FormVLayout.addWidget(self.donationsNavbarQFrame)

        self.donationsPageQFrame = QFrame(Form)
        self.donationsPageQFrame.setObjectName(u"donationsPageQFrame")
        self.donationsCoreTeamQWidgetVLayout = QVBoxLayout(self.donationsPageQFrame)
        self.donationsCoreTeamQWidgetVLayout.setSpacing(14)
        self.donationsCoreTeamQWidgetVLayout.setObjectName(u"donationsCoreTeamQWidgetVLayout")
        self.donationsCoreTeamQWidgetVLayout.setContentsMargins(10, 10, 10, 10)
        self.donationsCardsQFrame = QFrame(self.donationsPageQFrame)
        self.donationsCardsQFrame.setObjectName(u"donationsCardsQFrame")
        self.donationsCardsQFrameVLayout = QVBoxLayout(self.donationsCardsQFrame)
        self.donationsCardsQFrameVLayout.setSpacing(12)
        self.donationsCardsQFrameVLayout.setObjectName(u"donationsCardsQFrameVLayout")
        self.donationsCardsQFrameVLayout.setContentsMargins(0, 0, 0, 0)

        self.donationsCoreTeamQWidgetVLayout.addWidget(self.donationsCardsQFrame)

        self.donationsCaptionQLabel = QLabel(self.donationsPageQFrame)
        self.donationsCaptionQLabel.setObjectName(u"donationsCaptionQLabel")

        self.donationsCoreTeamQWidgetVLayout.addWidget(self.donationsCaptionQLabel)


        self.FormVLayout.addWidget(self.donationsPageQFrame)


        self.retranslateUi(Form)

        QMetaObject.connectSlotsByName(Form)
    # setupUi

    def retranslateUi(self, Form):
        Form.setWindowTitle(QCoreApplication.translate("Form", u"Form", None))
        self.donationsQLabel.setText(QCoreApplication.translate("Form", u"Donations", None))
        self.donationsCaptionQLabel.setText(QCoreApplication.translate("Form", u"Caption", None))
    # retranslateUi

