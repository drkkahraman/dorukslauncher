"""
DorukLauncher - Windows Modern Setup Wizard
GUI installer for Windows users:
- Select install folder (e.g. C:\\Users\\...\\AppData\\Local\\DorukLauncher)
- Create Desktop Shortcut
- Create Start Menu Shortcut
- Install dependencies
- Launch application upon completion
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QWizard, QWizardPage, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox, QProgressBar,
    QFileDialog, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap

WIZARD_STYLE = """
QWizard {
    background-color: #0b0f19;
    color: #e2e8f0;
    font-family: 'Segoe UI', sans-serif;
}
QWizardPage {
    background-color: #0b0f19;
}
QLabel {
    color: #e2e8f0;
    font-size: 13px;
}
QLabel#title {
    font-size: 20px;
    font-weight: 800;
    color: #38bdf8;
}
QLabel#sub {
    font-size: 13px;
    color: #94a3b8;
}
QLineEdit {
    background-color: #090d16;
    border: 1.5px solid #273549;
    border-radius: 8px;
    padding: 9px 12px;
    color: #ffffff;
}
QLineEdit:focus {
    border-color: #38bdf8;
}
QPushButton {
    background-color: #2563eb;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #1d4ed8;
}
QCheckBox {
    color: #cbd5e1;
    font-weight: 600;
}
QProgressBar {
    background-color: #090d16;
    border: 1px solid #1e293b;
    border-radius: 6px;
    height: 16px;
    text-align: center;
    color: #ffffff;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #38bdf8);
    border-radius: 5px;
}
"""

class InstallWorker(QThread):
    progress_signal = pyqtSignal(int, str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, target_dir, create_desktop, create_startmenu):
        super().__init__()
        self.target_dir = Path(target_dir)
        self.create_desktop = create_desktop
        self.create_startmenu = create_startmenu

    def run(self):
        try:
            self.progress_signal.emit(15, "Hedef dizin oluşturuluyor...")
            self.target_dir.mkdir(parents=True, exist_ok=True)

            source_dir = Path(__file__).parent.resolve()
            files_to_copy = [
                "main.py", "launcher_core.py", "advanced_features.py",
                "modrinth_api.py", "network_manager.py", "skin_helper.py",
                "icon.png", "icon.ico", "launch_windows.bat", "README.md"
            ]

            self.progress_signal.emit(35, "Uygulama dosyaları kopyalanıyor...")
            for fname in files_to_copy:
                src = source_dir / fname
                if src.exists():
                    shutil.copy2(src, self.target_dir / fname)

            # Create Windows launcher VBS / shortcut script
            self.progress_signal.emit(65, "Kısayollar hazırlanıyor...")
            bat_path = self.target_dir / "launch_windows.bat"
            vbs_runner = self.target_dir / "DorukLauncher.vbs"
            with open(vbs_runner, "w", encoding="utf-8") as f:
                f.write(f'CreateObject("WScript.Shell").Run """" & "{str(bat_path)}" & """", 0, False\n')

            # Desktop Shortcut
            if self.create_desktop:
                self.create_windows_shortcut("DorukLauncher", str(vbs_runner), str(self.target_dir / "icon.png"), desktop=True)

            # Start Menu Shortcut
            if self.create_startmenu:
                self.create_windows_shortcut("DorukLauncher", str(vbs_runner), str(self.target_dir / "icon.png"), desktop=False)

            self.progress_signal.emit(85, "Python bağımlılıkları kontrol ediliyor...")
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "PyQt6", "minecraft-launcher-lib", "requests"], check=False)
            except Exception:
                pass

            self.progress_signal.emit(100, "Kurulum başarıyla tamamlandı!")
            self.finished_signal.emit(True, str(self.target_dir))
        except Exception as e:
            self.finished_signal.emit(False, str(e))

    def create_windows_shortcut(self, name, target, icon, desktop=True):
        try:
            import winshell
            from win32com.client import Dispatch
            shell = Dispatch('WScript.Shell')
            loc = winshell.desktop() if desktop else winshell.programs()
            shortcut_path = os.path.join(loc, f"{name}.lnk")
            shortcut = shell.CreateShortCut(shortcut_path)
            shortcut.Targetpath = target
            shortcut.WorkingDirectory = str(self.target_dir)
            if os.path.exists(icon):
                shortcut.IconLocation = icon
            shortcut.save()
        except Exception:
            # Fallback using PowerShell
            try:
                folder = "$[Environment]::GetFolderPath('Desktop')" if desktop else "$[Environment]::GetFolderPath('Programs')"
                ps_script = f"""
                $WshShell = New-Object -comObject WScript.Shell
                $Shortcut = $WshShell.CreateShortcut("{folder}\\{name}.lnk")
                $Shortcut.TargetPath = "{target}"
                $Shortcut.WorkingDirectory = "{str(self.target_dir)}"
                $Shortcut.Save()
                """
                subprocess.run(["powershell", "-Command", ps_script], capture_output=True)
            except Exception:
                pass


class IntroPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Hoş Geldiniz")
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        icon_path = Path(__file__).parent / "icon.png"
        if icon_path.exists():
            lbl_ico = QLabel()
            lbl_ico.setPixmap(QIcon(str(icon_path)).pixmap(80, 80))
            lbl_ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(lbl_ico)

        t = QLabel("DorukLauncher Kurulum Sihirbazı'na Hoş Geldiniz")
        t.setObjectName("title")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(t)

        sub = QLabel(
            "Bu sihirbaz DorukLauncher'ı bilgisayarınıza kuracaktır.\n\n"
            "✨ Desteklenen Sürümler: Fabric 1.21.11, Fabric 1.20.1, Forge 1.20.1\n"
            "✨ Mod, Resource Pack ve Shader Pack yöneticisi\n"
            "✨ Çevrimdışı / Cracked kullanıcı hesabı desteği\n\n"
            "Devam etmek için 'İleri' butonuna tıklayın."
        )
        sub.setObjectName("sub")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)
        layout.addStretch()


class DirectoryPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Kurulum Konumu")
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        t = QLabel("Hedef Klasörü Seçin")
        t.setObjectName("title")
        layout.addWidget(t)

        sub = QLabel("DorukLauncher aşağıdaki klasöre kurulacaktır:")
        sub.setObjectName("sub")
        layout.addWidget(sub)

        row = QHBoxLayout()
        # Default Windows path
        if sys.platform == "win32":
            def_path = os.path.join(os.environ.get("LOCALAPPDATA", "C:\\"), "DorukLauncher")
        else:
            def_path = str(Path.home() / "DorukLauncher")

        self.path_input = QLineEdit(def_path)
        btn_browse = QPushButton("Gözat...")
        btn_browse.clicked.connect(self.browse)
        row.addWidget(self.path_input, stretch=1)
        row.addWidget(btn_browse)
        layout.addLayout(row)

        self.cb_desktop = QCheckBox("Masaüstüne Kısayol Oluştur")
        self.cb_desktop.setChecked(True)
        layout.addWidget(self.cb_desktop)

        self.cb_startmenu = QCheckBox("Başlat Menüsüne Ekle")
        self.cb_startmenu.setChecked(True)
        layout.addWidget(self.cb_startmenu)

        layout.addStretch()

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, "Kurulum Klasörü Seç")
        if d:
            self.path_input.setText(os.path.join(d, "DorukLauncher"))


class ProgressPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Kuruluyor")
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(16)

        t = QLabel("DorukLauncher Kuruluyor...")
        t.setObjectName("title")
        self.layout.addWidget(t)

        self.lbl_status = QLabel("Hazırlanıyor...")
        self.layout.addWidget(self.lbl_status)

        self.pbar = QProgressBar()
        self.pbar.setValue(0)
        self.layout.addWidget(self.pbar)

        self.layout.addStretch()
        self.is_done = False

    def initializePage(self):
        dir_page = self.wizard().page(1)
        target = dir_page.path_input.text()
        desktop = dir_page.cb_desktop.isChecked()
        startmenu = dir_page.cb_startmenu.isChecked()

        self.worker = InstallWorker(target, desktop, startmenu)
        self.worker.progress_signal.connect(self.update_progress)
        self.worker.finished_signal.connect(self.install_finished)
        self.worker.start()

    def update_progress(self, val, msg):
        self.pbar.setValue(val)
        self.lbl_status.setText(msg)

    def install_finished(self, success, msg):
        self.is_done = True
        self.completeChanged.emit()
        if success:
            self.lbl_status.setText("Kurulum başarıyla tamamlandı!")
            self.wizard().target_installed_path = msg
        else:
            self.lbl_status.setText(f"Hata: {msg}")

    def isComplete(self):
        return self.is_done


class CompletePage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Kurulum Tamamlandı")
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        t = QLabel("Tebrikler! Kurulum Tamamlandı")
        t.setObjectName("title")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(t)

        sub = QLabel("DorukLauncher bilgisayarınıza başarıyla kuruldu.\nKısayoldan veya aşağıdaki kutuyu işaretleyerek hemen başlatabilirsiniz.")
        sub.setObjectName("sub")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)

        self.cb_launch = QCheckBox("DorukLauncher'ı Şimdi Başlat")
        self.cb_launch.setChecked(True)
        layout.addWidget(self.cb_launch, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()


class WindowsSetupWizard(QWizard):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DorukLauncher Setup Wizard")
        self.resize(600, 420)
        self.setStyleSheet(WIZARD_STYLE)

        icon_path = Path(__file__).parent / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.setWizardStyle(QWizard.WizardStyle.ModernStyle)
        self.target_installed_path = ""

        self.addPage(IntroPage())
        self.addPage(DirectoryPage())
        self.page_prog = ProgressPage()
        self.addPage(self.page_prog)
        self.page_comp = CompletePage()
        self.addPage(self.page_comp)

        self.button(QWizard.WizardButton.NextButton).setText("İleri >")
        self.button(QWizard.WizardButton.BackButton).setText("< Geri")
        self.button(QWizard.WizardButton.FinishButton).setText("Son")
        self.button(QWizard.WizardButton.CancelButton).setText("İptal")

        self.finished.connect(self.on_finish)

    def on_finish(self, result):
        if self.page_comp.cb_launch.isChecked() and self.target_installed_path:
            bat = Path(self.target_installed_path) / "launch_windows.bat"
            if bat.exists():
                if sys.platform == "win32":
                    os.startfile(str(bat))
                else:
                    subprocess.Popen(["bash", str(Path(self.target_installed_path) / "main.py")])


def main():
    app = QApplication(sys.argv)
    wiz = WindowsSetupWizard()
    wiz.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
