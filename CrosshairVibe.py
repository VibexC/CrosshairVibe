import sys, os, json, base64, zlib, ctypes, time, re
from pathlib import Path
from PySide6 import QtCore, QtGui, QtWidgets

APP_NAME = 'CrosshairVibe'
BASE = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / APP_NAME
PNG_DIR = BASE / 'crosshairs'
JSON_DIR = BASE / 'json'  # legacy import folder
LIBRARY_FILE = BASE / 'crosshairs.json'
def resource_path(name):
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    return base / name

BUNDLED_LIBRARY = resource_path('preset_library.json')
APP_ICON = resource_path('crosshairvibe.ico')
CONFIG = BASE / 'config.json'
GRID_SIZES = (4, 8, 16, 32)
SCALES = (25, 50, 75, 100, 125, 150, 200, 300, 400, 500)

# Names shipped with the app are built-in presets, not user-created crosshairs.
BUILTIN_NAMES = {
    f'{style}_{grid}x{grid}'
    for style in ('Classic', 'Compact_Dot', 'Open_Cross', 'Long_Cross',
                  'Tactical', 'Dot_And_Cross', 'Four_Arms', 'Ring', 'Square')
    for grid in GRID_SIZES
} | {
    'Plus_4x4', 'Dot_4x4', 'X_4x4', 'Classic_8x8', 'Dot_8x8',
    'Circle_8x8', 'Default_Green', 'Tactical', 'Small_Dot',
    'Precision', 'Fine_Cross', 'Open_Circle'
}


def ensure_dirs():
    PNG_DIR.mkdir(parents=True, exist_ok=True)


def vk_name(vk):
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A: return chr(vk)
    return {0x20:'Space',0x09:'Tab',0x0D:'Enter',0x1B:'Esc',0x10:'Shift',0x11:'Ctrl',0x12:'Alt',0x70:'F1',0x71:'F2',0x72:'F3',0x73:'F4',0x74:'F5',0x75:'F6',0x76:'F7',0x77:'F8',0x78:'F9',0x79:'F10',0x7A:'F11',0x7B:'F12'}.get(vk, f'VK {vk}')


def key_code_from_event(event):
    key = event.key()
    if QtCore.Qt.Key_A <= key <= QtCore.Qt.Key_Z: return int(key)
    if QtCore.Qt.Key_0 <= key <= QtCore.Qt.Key_9: return int(key)
    mapping = {QtCore.Qt.Key_Space:0x20, QtCore.Qt.Key_Tab:0x09, QtCore.Qt.Key_Return:0x0D, QtCore.Qt.Key_Enter:0x0D, QtCore.Qt.Key_Escape:0x1B, QtCore.Qt.Key_F1:0x70, QtCore.Qt.Key_F2:0x71, QtCore.Qt.Key_F3:0x72, QtCore.Qt.Key_F4:0x73, QtCore.Qt.Key_F5:0x74, QtCore.Qt.Key_F6:0x75, QtCore.Qt.Key_F7:0x76, QtCore.Qt.Key_F8:0x77, QtCore.Qt.Key_F9:0x78, QtCore.Qt.Key_F10:0x79, QtCore.Qt.Key_F11:0x7A, QtCore.Qt.Key_F12:0x7B}
    return mapping.get(key, 0)


class KeyCapture(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle('Press a key'); self.setModal(True); self.resize(280,90); self.vk = 0
        lay=QtWidgets.QVBoxLayout(self); self.label=QtWidgets.QLabel('Press the key you want to assign…'); self.label.setAlignment(QtCore.Qt.AlignCenter); lay.addWidget(self.label)
    def keyPressEvent(self, e):
        if e.key() in (QtCore.Qt.Key_Shift, QtCore.Qt.Key_Control, QtCore.Qt.Key_Alt): return
        self.vk=key_code_from_event(e)
        if self.vk: self.accept()


def preset_cells(grid, style, color):
    """Build mathematically centered and four-way symmetric pixel crosshairs."""
    n = int(grid)
    cells = {}
    def put(x, y):
        if 0 <= x < n and 0 <= y < n:
            cells[(int(x), int(y))] = color
    key = style.lower().replace(' ', '_').replace('+', '_and_')
    if n == 4:
        patterns = {
            'classic': [(1,0),(2,0),(1,3),(2,3),(0,1),(0,2),(3,1),(3,2)],
            'dot': [(1,1),(2,1),(1,2),(2,2)],
            'compact_dot': [(1,1),(2,1),(1,2),(2,2)],
            'outline_cross': [(1,0),(2,0),(1,3),(2,3),(0,1),(0,2),(3,1),(3,2)],
            'open_cross': [(1,0),(2,0),(1,3),(2,3),(0,1),(0,2),(3,1),(3,2)],
            'long': [(1,0),(2,0),(1,1),(2,1),(1,2),(2,2),(1,3),(2,3),(0,1),(0,2),(3,1),(3,2)],
            'tactical': [(1,0),(2,0),(0,1),(3,1),(0,2),(3,2),(1,3),(2,3)],
            'dot_and_cross': [(1,0),(2,0),(0,1),(3,1),(0,2),(3,2),(1,3),(2,3),(1,1),(2,1),(1,2),(2,2)],
            'four_arms': [(1,0),(2,0),(0,1),(3,1),(0,2),(3,2),(1,3),(2,3)],
            'ring': [(1,0),(2,0),(0,1),(3,1),(0,2),(3,2),(1,3),(2,3)],
            'square': [(0,0),(1,0),(2,0),(3,0),(0,1),(3,1),(0,2),(3,2),(0,3),(1,3),(2,3),(3,3)]
        }
        for x, y in patterns.get(key, patterns['classic']): put(x, y)
        return cells

    # An even grid's true centre is the intersection between its four centre cells.
    lo, hi = n // 2 - 1, n // 2
    def center_block():
        for y in (lo, hi):
            for x in (lo, hi): put(x, y)
    def cross_layer(distance):
        # Add a complete four-way symmetric layer around the central 2x2 block.
        for offset in (-distance, distance + 1):
            for y in (lo, hi): put(lo + offset, y)
            for x in (lo, hi): put(x, lo + offset)

    if key in ('dot', 'compact_dot'):
        center_block()
    elif key == 'ring':
        mid = n / 2.0
        radius = max(1.0, n * 0.23)
        thickness = max(0.65, n * 0.045)
        for y in range(n):
            for x in range(n):
                d = ((x + 0.5 - mid) ** 2 + (y + 0.5 - mid) ** 2) ** 0.5
                if abs(d - radius) <= thickness: put(x, y)
    elif key == 'square':
        inset = max(1, n // 4)
        for x in range(inset, n - inset): put(x, inset); put(x, n - inset - 1)
        for y in range(inset, n - inset): put(inset, y); put(n - inset - 1, y)
    elif key == 'four_arms':
        start = max(1, n // 8)
        outer = max(start, n // 2 - 1)
        for d in range(start, outer + 1): cross_layer(d)
    else:
        if key == 'long':
            inner, outer = 0, n // 2 - 1
        elif key in ('open_cross', 'outline_cross'):
            inner, outer = 2, max(2, n // 2 - 1)
        elif key == 'tactical':
            inner, outer = max(1, n // 6), max(2, n // 2 - 2)
        else:
            inner, outer = 0, max(1, n // 2 - 2)
        for d in range(inner, outer + 1): cross_layer(d)
        if key in ('tactical', 'dot_and_cross', 'dot_and_crosshair'):
            center_block()
    return cells



class PixelCanvas(QtWidgets.QWidget):
    changed=QtCore.Signal()
    def __init__(self, grid=16, parent=None):
        super().__init__(parent); self.grid=grid; self.cells={}; self.color='#ffffff'; self.tool='draw'; self.grid_brightness=65; self.setMinimumSize(320,320); self.setMouseTracking(True)
    def set_grid(self, n):
        old=self.grid; self.grid=n; self.cells={(min(n-1,x* n//old),min(n-1,y*n//old)):c for (x,y),c in self.cells.items()}; self.update(); self.changed.emit()
    def rect_grid(self):
        side=min(self.width(),self.height())-16; side=max(self.grid,side-side%self.grid); return QtCore.QRect((self.width()-side)//2,(self.height()-side)//2,side,side)
    def paintEvent(self,e):
        p=QtGui.QPainter(self); brightness=max(0,min(100,int(self.grid_brightness))); bg=QtGui.QColor.fromHsv(215,18,max(18,76-int(brightness*0.48))); p.fillRect(self.rect(),bg); r=self.rect_grid(); cell=r.width()/self.grid
        for y in range(self.grid):
            for x in range(self.grid):
                base=max(24,92-int(brightness*0.48)); delta=18; c=QtGui.QColor.fromHsv(215,12,min(255,base+(delta if (x+y)%2==0 else 0))); p.fillRect(QtCore.QRectF(r.x()+x*cell,r.y()+y*cell,cell+0.5,cell+0.5),c)
                if (x,y) in self.cells: p.fillRect(QtCore.QRectF(r.x()+x*cell,r.y()+y*cell,cell+0.5,cell+0.5),QtGui.QColor(self.cells[(x,y)]))
        line_value=int(45 + max(0,min(100,self.grid_brightness))*1.9)
        grid_color=QtGui.QColor.fromHsv(215,18,line_value)
        p.setPen(QtGui.QPen(grid_color,1))
        for i in range(self.grid+1):
            pos=round(i*cell); p.drawLine(r.x()+pos,r.y(),r.x()+pos,r.bottom()); p.drawLine(r.x(),r.y()+pos,r.right(),r.y()+pos)
        p.setPen(QtGui.QPen(QtGui.QColor('#ffcf66'),1,QtCore.Qt.DashLine)); p.drawLine(r.center().x(),r.top(),r.center().x(),r.bottom()); p.drawLine(r.left(),r.center().y(),r.right(),r.center().y())
    def paint_at(self,pos):
        r=self.rect_grid()
        if not r.contains(pos): return
        cell=r.width()/self.grid; x=int((pos.x()-r.x())/cell); y=int((pos.y()-r.y())/cell)
        if self.tool=='erase': self.cells.pop((x,y),None)
        else: self.cells[(x,y)]=self.color
        self.update(); self.changed.emit()
    def mousePressEvent(self,e):
        if e.button()==QtCore.Qt.LeftButton: self.paint_at(e.position().toPoint())
    def mouseMoveEvent(self,e):
        if e.buttons() & QtCore.Qt.LeftButton: self.paint_at(e.position().toPoint())
    def clear(self): self.cells.clear(); self.update(); self.changed.emit()


def draw_crosshair(cells, grid, outline, outline_px=1):
    # Render pixel-art cells with a clean outline into a transparent square PNG.
    size=256; img=QtGui.QImage(size,size,QtGui.QImage.Format_ARGB32); img.fill(QtCore.Qt.transparent); p=QtGui.QPainter(img); p.setRenderHint(QtGui.QPainter.Antialiasing,False)
    step=size/grid
    if outline and outline_px>0:
        p.setPen(QtCore.Qt.NoPen); p.setBrush(QtGui.QColor(outline))
        for (x,y),col in cells.items(): p.drawRect(QtCore.QRectF(x*step-outline_px,y*step-outline_px,step+2*outline_px,step+2*outline_px))
    p.setPen(QtCore.Qt.NoPen)
    for (x,y),col in cells.items(): p.setBrush(QtGui.QColor(col)); p.drawRect(QtCore.QRectF(x*step,y*step,step,step))
    p.end(); return img


def crosshair_payload(name, grid, cells, outline, opacity, scale):
    return {'format':'CrosshairVibe','version':1,'name':name,'grid':grid,'cells':[{'x':x,'y':y,'color':c} for (x,y),c in sorted(cells.items(),key=lambda z:(z[0][1],z[0][0]))], 'outline':outline,'transparency':opacity,'scale':scale,'base_size':64}


def encode_code(payload):
    raw=json.dumps(payload,separators=(',',':')).encode(); return 'CV1:'+base64.urlsafe_b64encode(zlib.compress(raw,9)).decode().rstrip('=')


def decode_code(code):
    code=code.strip()
    if not code.startswith('CV1:'): raise ValueError('Unknown crosshair code. Expected CV1: prefix.')
    token=code[4:]; token += '='*((4-len(token)%4)%4); obj=json.loads(zlib.decompress(base64.urlsafe_b64decode(token)))
    if obj.get('format')!='CrosshairVibe' or int(obj.get('version',0))!=1: raise ValueError('Unsupported crosshair JSON format.')
    return obj


class Overlay(QtWidgets.QWidget):
    def __init__(self, manager):
        super().__init__(); self.manager=manager
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint|QtCore.Qt.WindowStaysOnTopHint|QtCore.Qt.Tool|QtCore.Qt.WindowTransparentForInput)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground); self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents); self.setGeometry(QtGui.QGuiApplication.primaryScreen().geometry()); self.hide()
    def paintEvent(self,e):
        m=self.manager
        if not m.visible or (not m.active and not getattr(m,'live_editing',False)): return
        p=QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform,False)
        if getattr(m,'live_editing',False) and hasattr(m,'canvas'):
            cells=m.canvas.cells; grid=m.canvas.grid; outline=getattr(m,'outline','#000000'); thickness=m.outline_width.value() if hasattr(m,'outline_width') else 1
            img=draw_crosshair(cells,grid,outline,thickness); pix=QtGui.QPixmap.fromImage(img)
            base=int(m.size_combo.currentText()) if hasattr(m,'size_combo') else m.base_size; scale=int(m.scale_combo.currentText().rstrip('%'))/100 if hasattr(m,'scale_combo') else m.scale/100; opacity=m.opacity_slider.value()/100 if hasattr(m,'opacity_slider') else m.transparency/100
        else:
            pix=QtGui.QPixmap(str(PNG_DIR/(m.active+'.png')))
            if pix.isNull(): return
            base=m.base_size; scale=m.scale/100; opacity=m.transparency/100
        w=max(4,int(base*scale)); h=max(4,int(base*scale)); pix=pix.scaled(w,h,QtCore.Qt.IgnoreAspectRatio,QtCore.Qt.FastTransformation)
        pix.setDevicePixelRatio(1); p.setOpacity(1.0-opacity); center=self.rect().center(); p.drawPixmap(center.x()-w//2,center.y()-h//2,w,h,pix)


class PreviewTile(QtWidgets.QFrame):
    clicked=QtCore.Signal(str)
    delete_requested=QtCore.Signal(str)
    keybind_requested=QtCore.Signal(str)
    def __init__(self, name, path, custom=False, key_text='Not set', parent=None):
        super().__init__(parent); self.name=name; self.custom=custom
        self.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.setStyleSheet('QFrame{background:#242a33;border:1px solid #46505e;border-radius:8px} QLabel{border:0;background:transparent;color:#e8edf4}')
        outer=QtWidgets.QVBoxLayout(self); outer.setContentsMargins(6,5,6,7)
        top=QtWidgets.QHBoxLayout(); top.addWidget(QtWidgets.QLabel('Preset' if not custom else 'Custom')); top.addStretch(1)
        self.delete_btn=QtWidgets.QToolButton(); self.delete_btn.setText('✕'); self.delete_btn.setToolTip('Delete this crosshair'); self.delete_btn.setCursor(QtCore.Qt.PointingHandCursor); self.delete_btn.setFixedSize(23,23); self.delete_btn.setStyleSheet('QToolButton{background:#c62828;color:white;border:0;border-radius:11px;font-weight:bold} QToolButton:hover{background:#f44336}')
        self.delete_btn.clicked.connect(lambda:self.delete_requested.emit(self.name)); top.addWidget(self.delete_btn); outer.addLayout(top)
        img=QtWidgets.QLabel(); img.setAlignment(QtCore.Qt.AlignCenter); img.setFixedSize(92,72); pix=QtGui.QPixmap(str(path)); img.setPixmap(pix.scaled(68,68,QtCore.Qt.KeepAspectRatio,QtCore.Qt.FastTransformation)); outer.addWidget(img,0,QtCore.Qt.AlignCenter)
        lab=QtWidgets.QLabel(name); lab.setAlignment(QtCore.Qt.AlignCenter); lab.setWordWrap(True); outer.addWidget(lab)
        bottom=QtWidgets.QHBoxLayout(); self.key_label=QtWidgets.QLabel(key_text); self.key_label.setStyleSheet('color:#aeb8c6;border:0'); bottom.addWidget(self.key_label,1)
        self.set_key_btn=QtWidgets.QPushButton('Set'); self.set_key_btn.setFixedWidth(54); self.set_key_btn.clicked.connect(lambda:self.keybind_requested.emit(self.name)); bottom.addWidget(self.set_key_btn); outer.addLayout(bottom)
        self.setCursor(QtCore.Qt.PointingHandCursor)
    def mousePressEvent(self,e):
        if e.button()==QtCore.Qt.LeftButton: self.clicked.emit(self.name)



class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__(); ensure_dirs(); self.setWindowIcon(QtGui.QIcon(str(APP_ICON))); self.setWindowTitle('CrosshairVibe'); self.resize(1000,760); self.setMinimumSize(820,620)
        self.items={}; self.binds={}; self.active='Classic_16x16'; self.visible=True; self.scale=100; self.base_size=64; self.transparency=0; self.grid_brightness=65; self.toggle_vk=0x35; self.edges={}; self.live_editing=False; self._load_config(); self._seed_library()
        central=QtWidgets.QWidget(); self.setCentralWidget(central); root=QtWidgets.QVBoxLayout(central)
        self.tabs=QtWidgets.QTabWidget(); root.addWidget(self.tabs)
        self._build_customizer(); self._build_library(); self._build_keybinds()
        self.canvas.changed.connect(self.live_update)
        self.overlay=Overlay(self); self.timer=QtCore.QTimer(self); self.timer.timeout.connect(self.poll_keys); self.timer.start(15)
        self.refresh_all(); self._select_combo(self.active); self._sync_controls()
    def _load_config(self):
        try:
            cfg=json.loads(CONFIG.read_text('utf-8')); self.active=cfg.get('active','Default_Green'); self.visible=bool(cfg.get('visible',True)); self.scale=int(cfg.get('scale',100)); self.base_size=int(cfg.get('base_size',64)); self.transparency=int(cfg.get('transparency',0)); self.toggle_vk=int(cfg.get('toggle_vk',0x35)); self.grid_brightness=int(cfg.get('grid_brightness',65)); self.binds=cfg.get('binds',{}) if isinstance(cfg.get('binds',{}),dict) else {}
        except Exception: pass
    def _save_config(self):
        CONFIG.write_text(json.dumps({'active':self.active,'visible':self.visible,'scale':self.scale,'base_size':self.base_size,'transparency':self.transparency,'toggle_vk':self.toggle_vk,'grid_brightness':self.grid_brightness,'binds':self.binds},indent=2),'utf-8')
    def _read_library(self):
        if LIBRARY_FILE.exists():
            try: data=json.loads(LIBRARY_FILE.read_text('utf-8'))
            except Exception: data={}
        else: data={}
        if not isinstance(data,dict): data={}
        data.setdefault('crosshairs',[]); data.setdefault('deleted_presets',[])
        if BUNDLED_LIBRARY.exists():
            try: bundled=json.loads(BUNDLED_LIBRARY.read_text('utf-8'))
            except Exception: bundled={}
            deleted=set(data['deleted_presets'])
            existing={x.get('name'):i for i,x in enumerate(data['crosshairs']) if isinstance(x,dict)}
            for item in bundled.get('crosshairs',[]):
                if not isinstance(item,dict) or item.get('name') in deleted: continue
                name=item.get('name')
                if name not in existing:
                    data['crosshairs'].append(item); existing[name]=len(data['crosshairs'])-1
                elif data['crosshairs'][existing[name]].get('source')=='preset':
                    data['crosshairs'][existing[name]]=item
        # Migrate old per-crosshair JSON files into the single local library.
        known={x.get('name') for x in data['crosshairs'] if isinstance(x,dict)}
        for jp in JSON_DIR.glob('*.json'):
            try:
                item=json.loads(jp.read_text('utf-8')); name=str(item.get('name') or jp.stem)
                if int(item.get('grid',0)) in GRID_SIZES:
                    item['name']=name; item.setdefault('source','preset' if name in BUILTIN_NAMES else 'custom')
                    existing=next((i for i,x in enumerate(data['crosshairs']) if isinstance(x,dict) and x.get('name')==name),None)
                    if existing is None:
                        data['crosshairs'].append(item); known.add(name)
                    elif item.get('source')=='custom' and data['crosshairs'][existing].get('source')=='preset':
                        data['crosshairs'][existing]=item
            except Exception: pass
        return data

    def _write_library(self):
        LIBRARY_FILE.write_text(json.dumps(self.library,indent=2),'utf-8')

    def _cleanup_legacy_files(self):
        if not JSON_DIR.exists(): return
        for jp in JSON_DIR.glob('*.json'):
            if jp.stem in self.items: jp.unlink(missing_ok=True)
        for cp in JSON_DIR.glob('*.code.txt'):
            if cp.name[:-9] in self.items: cp.unlink(missing_ok=True)
        try: JSON_DIR.rmdir()
        except OSError: pass

    def _seed_library(self):
        ensure_dirs(); self.library=self._read_library(); deleted=set(self.library.get('deleted_presets',[]))
        for item in self.library.get('crosshairs',[]):
            try:
                name=str(item['name']); n=int(item['grid'])
                if n not in GRID_SIZES: continue
                self.items[name]=item
                pp=PNG_DIR/(name+'.png')
                if item.get('source')=='preset' or not pp.exists():
                    cells={(int(c['x']),int(c['y'])):str(c.get('color','#ffffff')) for c in item.get('cells',[])}
                    draw_crosshair(cells,n,item.get('outline','#000000'),1).save(str(pp),'PNG')
            except Exception: continue
        # Create/repair the local copy of the bundled library, but never restore
        # presets explicitly deleted by the user.
        self.library['crosshairs']=[x for x in self.library.get('crosshairs',[]) if x.get('name') not in deleted]
        if not self.items:
            self.active='Classic_16x16'
        if self.active not in self.items:
            names=sorted(self.items)
            self.active=names[0] if names else ''
        self._write_library(); self._cleanup_legacy_files(); self._save_config()


    def _build_customizer(self):
        page=QtWidgets.QWidget(); self.tabs.addTab(page,'Crosshair Customizer'); lay=QtWidgets.QHBoxLayout(page); left=QtWidgets.QVBoxLayout(); right=QtWidgets.QVBoxLayout(); lay.addLayout(left,3); lay.addLayout(right,2)
        self.canvas=PixelCanvas(16); left.addWidget(self.canvas,1)
        row=QtWidgets.QHBoxLayout(); self.grid_combo=QtWidgets.QComboBox(); self.grid_combo.addItems([f'{n} x {n}' for n in GRID_SIZES]); self.grid_combo.setCurrentText('16 x 16'); row.addWidget(QtWidgets.QLabel('Grid size')); row.addWidget(self.grid_combo); left.addLayout(row)
        self.grid_brightness_slider=QtWidgets.QSlider(QtCore.Qt.Horizontal); self.grid_brightness_slider.setRange(0,100); self.grid_brightness_slider.setValue(self.grid_brightness); self.grid_brightness_label=QtWidgets.QLabel(f'Grid brightness: {self.grid_brightness}%'); left.addWidget(self.grid_brightness_label); left.addWidget(self.grid_brightness_slider); self.grid_brightness_slider.valueChanged.connect(self.grid_brightness_changed); self.canvas.grid_brightness=self.grid_brightness
        tools=QtWidgets.QHBoxLayout(); self.draw_btn=QtWidgets.QPushButton('Draw'); self.erase_btn=QtWidgets.QPushButton('Erase'); self.clear_btn=QtWidgets.QPushButton('Clear'); self.color_btn=QtWidgets.QPushButton('Pixel color'); self.change_color_btn=QtWidgets.QPushButton('Change color'); self.outline_btn=QtWidgets.QPushButton('Outline color'); [tools.addWidget(b) for b in (self.draw_btn,self.erase_btn,self.clear_btn,self.color_btn,self.change_color_btn,self.outline_btn)]; left.addLayout(tools)
        self.name_edit=QtWidgets.QLineEdit('My_Crosshair'); self.name_edit.setPlaceholderText('Crosshair name'); right.addWidget(QtWidgets.QLabel('Crosshair name')); right.addWidget(self.name_edit)
        self.preview_combo=QtWidgets.QComboBox(); self.preview_combo.setIconSize(QtCore.QSize(40,40)); right.addWidget(QtWidgets.QLabel('Saved crosshairs')); right.addWidget(self.preview_combo)
        self.size_combo=QtWidgets.QComboBox(); self.size_combo.addItems([str(x) for x in (16,24,32,48,64,80,96,128,160,192,256)]); self.size_combo.setCurrentText('64'); right.addWidget(QtWidgets.QLabel('Crosshair size (pixels)')); right.addWidget(self.size_combo)
        self.scale_combo=QtWidgets.QComboBox(); self.scale_combo.addItems([f'{x}%' for x in SCALES]); self.scale_combo.setCurrentText('100%'); right.addWidget(QtWidgets.QLabel('Scale')); right.addWidget(self.scale_combo)
        self.opacity_slider=QtWidgets.QSlider(QtCore.Qt.Horizontal); self.opacity_slider.setRange(0,100); self.opacity_slider.setValue(0); self.opacity_label=QtWidgets.QLabel('Transparency: 0%'); right.addWidget(self.opacity_label); right.addWidget(self.opacity_slider)
        self.outline_width=QtWidgets.QDoubleSpinBox(); self.outline_width.setRange(0.0,12.0); self.outline_width.setDecimals(2); self.outline_width.setSingleStep(0.25); self.outline_width.setValue(1.0); self.outline_width.setSuffix(' px'); self.outline_width.setKeyboardTracking(False); right.addWidget(QtWidgets.QLabel('Outline thickness')); right.addWidget(self.outline_width)
        for label,slot in [('Save crosshair',self.save_current),('Load PNG',self.load_png),('Import crosshair',self.import_json_code),('Copy crosshair code',self.export_json_code)]:
            b=QtWidgets.QPushButton(label); right.addWidget(b); b.clicked.connect(slot)
        self.code_box=QtWidgets.QPlainTextEdit(); self.code_box.setPlaceholderText('Crosshair code (CV1:...) appears here; paste a code here to import.'); self.code_box.setMaximumHeight(95); right.addWidget(self.code_box); right.addStretch(1)
        self.grid_combo.currentTextChanged.connect(self.change_grid); self.outline_width.valueChanged.connect(self.live_update); self.draw_btn.clicked.connect(lambda:self.set_tool('draw')); self.erase_btn.clicked.connect(lambda:self.set_tool('erase')); self.clear_btn.clicked.connect(self.canvas.clear); self.color_btn.clicked.connect(self.pick_color); self.change_color_btn.clicked.connect(self.change_all_pixel_colors); self.outline_btn.clicked.connect(self.pick_outline); self.preview_combo.currentIndexChanged.connect(self.combo_selected); self.scale_combo.currentTextChanged.connect(self.scale_changed); self.size_combo.currentTextChanged.connect(self.size_changed); self.opacity_slider.valueChanged.connect(self.opacity_changed)


    def _build_library(self):
        page=QtWidgets.QWidget(); self.tabs.addTab(page,'Crosshair Previews'); v=QtWidgets.QVBoxLayout(page); v.addWidget(QtWidgets.QLabel('Select a crosshair to activate it. Use Set to assign its keybind or ✕ to delete it.'))
        self.grid_tabs=QtWidgets.QTabWidget(); v.addWidget(self.grid_tabs,1); self.grid_pages={}
        for n in GRID_SIZES:
            sc=QtWidgets.QScrollArea(); sc.setWidgetResizable(True); content=QtWidgets.QWidget(); grid=QtWidgets.QGridLayout(content); grid.setAlignment(QtCore.Qt.AlignTop|QtCore.Qt.AlignLeft); sc.setWidget(content); self.grid_tabs.addTab(sc,f'{n} x {n}'); self.grid_pages[n]=(content,grid)
        self.scan_btn=QtWidgets.QPushButton('Check for new crosshairs'); self.scan_btn.setToolTip('Scan the saved PNG and legacy JSON folders without restarting.'); self.scan_btn.clicked.connect(self.scan_new_crosshairs); self.grid_tabs.setCornerWidget(self.scan_btn,QtCore.Qt.TopRightCorner)

    def _build_keybinds(self):
        page=QtWidgets.QWidget(); self.tabs.addTab(page,'Keybinds'); v=QtWidgets.QVBoxLayout(page); v.addWidget(QtWidgets.QLabel('Global crosshair controls'))
        self.toggle_btn=QtWidgets.QPushButton(); self.toggle_btn.clicked.connect(self.capture_toggle); v.addWidget(self.toggle_btn)
        v.addWidget(QtWidgets.QLabel('Per-crosshair keybinds are set directly on each tile in the Crosshair Previews tab.'))
        v.addStretch(1)


    def grid_brightness_changed(self,value):
        self.grid_brightness=value; self.canvas.grid_brightness=value; self.grid_brightness_label.setText(f'Grid brightness: {value}%'); self.canvas.update(); self._save_config()
    def set_tool(self,t): self.canvas.tool=t; self.draw_btn.setDown(t=='draw'); self.erase_btn.setDown(t=='erase')
    def change_grid(self,text):
        n=int(text.split()[0]); self.canvas.set_grid(n)
    def pick_color(self):
        c=QtWidgets.QColorDialog.getColor(QtGui.QColor(self.canvas.color),self,'Pixel color')
        if c.isValid(): self.canvas.color=c.name()
    def change_all_pixel_colors(self):
        initial = QtGui.QColor(next(iter(self.canvas.cells.values()), self.canvas.color))
        c = QtWidgets.QColorDialog.getColor(initial, self, 'Change color')
        if not c.isValid():
            return
        new_color = c.name()
        self.canvas.cells = {pos: new_color for pos in self.canvas.cells}
        self.canvas.color = new_color
        self.canvas.update()
        self.canvas.changed.emit()

    def pick_outline(self):
        c=QtWidgets.QColorDialog.getColor(QtGui.QColor(getattr(self,'outline','#000000')),self,'Outline color')
        if c.isValid(): self.outline=c.name(); self.live_update()
    def _current_payload(self):
        name=self.name_edit.text().strip() or 'My_Crosshair'; grid=self.canvas.grid
        payload=crosshair_payload(name,grid,self.canvas.cells,getattr(self,'outline','#000000'),self.opacity_slider.value(),int(self.scale_combo.currentText().rstrip('%'))); payload['base_size']=int(self.size_combo.currentText()); payload['outline_width']=self.outline_width.value(); return payload

    def _unique_name(self, requested):
        base=re.sub(r'[^A-Za-z0-9 _-]','',requested).strip().replace(' ','_') or 'Crosshair'
        used=set(self.items)
        if base not in used: return base
        number=1
        while f'{base}{number}' in used: number+=1
        return f'{base}{number}'

    def save_current(self):
        payload=self._current_payload(); name=self._unique_name(payload['name']); payload['name']=name; payload['source']='custom'
        cells={(int(c['x']),int(c['y'])):c['color'] for c in payload['cells']}; path=PNG_DIR/(name+'.png')
        draw_crosshair(cells,payload['grid'],payload['outline'],self.outline_width.value()).save(str(path),'PNG')
        self.library['crosshairs'].append(payload); self.items[name]=payload; self.active=name; self.live_editing=False
        self.scale=payload['scale']; self.transparency=payload.get('transparency',0); self._write_library(); self._save_config(); self.refresh_all(); self._select_combo(name); self.overlay.update()
        self.name_edit.setText(name); self.scan_status.setText(f'Saved “{name}” and refreshed the preview list.') if hasattr(self,'scan_status') else None
        QtWidgets.QMessageBox.information(self,'Saved',f'Saved crosshair: {name}\n\nPNG: {PNG_DIR}\nLibrary: {LIBRARY_FILE}')


    def load_png(self):
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,'Load PNG from saved PNG folder',str(PNG_DIR),'PNG images (*.png)')
        if not path: return
        img=QtGui.QImage(path)
        if img.isNull(): QtWidgets.QMessageBox.warning(self,'Load PNG','Could not read that PNG.'); return
        grid=self.canvas.grid; img=img.scaled(grid,grid,QtCore.Qt.IgnoreAspectRatio,QtCore.Qt.FastTransformation).convertToFormat(QtGui.QImage.Format_ARGB32); cells={}
        for y in range(grid):
            for x in range(grid):
                c=img.pixelColor(x,y)
                if c.alpha()>16: cells[(x,y)]=c.name()
        self.canvas.cells=cells; self.canvas.update(); self.name_edit.setText(Path(path).stem); self.tabs.setCurrentIndex(0); self.live_update()
    def import_json_code(self):
        code=self.code_box.toPlainText().strip()
        if code:
            try: obj=decode_code(code)
            except Exception as e: QtWidgets.QMessageBox.warning(self,'Import code',str(e)); return
        else:
            path,_=QtWidgets.QFileDialog.getOpenFileName(self,'Import crosshair JSON',str(BASE),'JSON files (*.json)')
            if not path: return
            try: obj=json.loads(Path(path).read_text('utf-8'))
            except Exception as e: QtWidgets.QMessageBox.warning(self,'Import JSON',str(e)); return
        try:
            n=int(obj['grid']); assert n in GRID_SIZES
            self.canvas.set_grid(n); self.grid_combo.setCurrentText(f'{n} x {n}'); self.canvas.cells={(int(c['x']),int(c['y'])):str(c.get('color','#ffffff')) for c in obj.get('cells',[])}; self.name_edit.setText(obj.get('name','Imported_Crosshair')); self.outline=obj.get('outline','#000000'); self.opacity_slider.setValue(int(obj.get('transparency',0))); self.size_combo.setCurrentText(str(int(obj.get('base_size',64)))); self.scale_combo.setCurrentText(f"{int(obj.get('scale',100))}%"); self.canvas.update(); self.tabs.setCurrentIndex(0); self.live_update()
        except Exception as e: QtWidgets.QMessageBox.warning(self,'Import','Invalid crosshair JSON: '+str(e))
    def export_json_code(self):
        payload=self._current_payload(); code=encode_code(payload); self.code_box.setPlainText(code); QtWidgets.QApplication.clipboard().setText(code)
        QtWidgets.QMessageBox.information(self,'Code copied','Crosshair code copied to the clipboard. No extra JSON or code files were created.')


    def scale_changed(self,text):
        try: self.scale=int(text.rstrip('%'))
        except: self.scale=100
        self._save_config(); self.overlay.update()
    def size_changed(self,text):
        try: self.base_size=int(text)
        except: self.base_size=64
        self._save_config(); self.overlay.update()
    def opacity_changed(self,value): self.transparency=value; self.opacity_label.setText(f'Transparency: {value}%'); self._save_config(); self.overlay.update()
    def combo_selected(self,index):
        """Load a saved crosshair into the editor instead of only activating it."""
        if index < 0:
            return
        name=self.preview_combo.itemData(index)
        if not name:
            return
        self.load_saved_to_customizer(name)

    def load_saved_to_customizer(self,name):
        payload=self.items.get(name)
        if not isinstance(payload,dict):
            return
        try:
            grid=int(payload.get('grid',16))
            if grid not in GRID_SIZES:
                raise ValueError(f'Unsupported grid size: {grid}')
            cells={}
            for cell in payload.get('cells',[]):
                x,y=int(cell['x']),int(cell['y'])
                if 0 <= x < grid and 0 <= y < grid:
                    cells[(x,y)]=str(cell.get('color','#ffffff'))

            # Block control signals while copying the saved settings into the editor.
            controls=(self.grid_combo,self.size_combo,self.scale_combo,self.opacity_slider,self.outline_width)
            for control in controls:
                control.blockSignals(True)
            self.canvas.set_grid(grid)
            self.grid_combo.setCurrentText(f'{grid} x {grid}')
            self.canvas.cells=cells
            self.name_edit.setText(name)
            self.outline=str(payload.get('outline','#000000'))
            self.size_combo.setCurrentText(str(int(payload.get('base_size',64))))
            self.scale_combo.setCurrentText(f"{int(payload.get('scale',100))}%")
            self.opacity_slider.setValue(int(payload.get('transparency',0)))
            self.outline_width.setValue(float(payload.get('outline_width',1.0)))
            for control in controls:
                control.blockSignals(False)

            self.scale=int(self.scale_combo.currentText().rstrip('%'))
            self.base_size=int(self.size_combo.currentText())
            self.transparency=self.opacity_slider.value()
            self.opacity_label.setText(f'Transparency: {self.transparency}%')
            self.canvas.update()
            self.live_editing=True
            self.tabs.setCurrentIndex(0)
            if hasattr(self,'overlay'):
                self.overlay.update()
                if self.visible:
                    self.overlay.show()
        except Exception as exc:
            for control in (self.grid_combo,self.size_combo,self.scale_combo,self.opacity_slider,self.outline_width):
                control.blockSignals(False)
            QtWidgets.QMessageBox.warning(self,'Load crosshair',f'Could not load “{name}” into the customizer:\n{exc}')
    def _select_combo(self,name):
        self.preview_combo.blockSignals(True)
        for i in range(self.preview_combo.count()):
            if self.preview_combo.itemData(i)==name: self.preview_combo.setCurrentIndex(i); break
        self.preview_combo.blockSignals(False)
    def activate(self,name):
        if name not in self.items or not (PNG_DIR/(name+'.png')).exists(): return
        self.active=name; self.live_editing=False; self._save_config(); self._select_combo(name); self.overlay.update()

    def is_custom_crosshair(self,path):
        item=self.items.get(path.stem,{})
        return item.get('source','custom')!='preset'

    def sorted_crosshair_paths(self):
        paths=[PNG_DIR/(name+'.png') for name in self.items if (PNG_DIR/(name+'.png')).exists()]
        return sorted(paths,key=lambda p:(not self.is_custom_crosshair(p),p.stem.casefold()))

    def _payload_from_png(self,path):
        img=QtGui.QImage(str(path))
        if img.isNull(): return None
        n=32; img=img.scaled(n,n,QtCore.Qt.IgnoreAspectRatio,QtCore.Qt.FastTransformation).convertToFormat(QtGui.QImage.Format_ARGB32); cells=[]
        for y in range(n):
            for x in range(n):
                c=img.pixelColor(x,y)
                if c.alpha()>16: cells.append({'x':x,'y':y,'color':c.name()})
        return {'format':'CrosshairVibe','version':1,'name':path.stem,'grid':n,'cells':cells,'outline':'#000000','transparency':0,'scale':100,'base_size':64,'source':'custom'}

    def scan_new_crosshairs(self):
        ensure_dirs(); known=set(self.items); added=[]
        # Import old sidecar JSON files first.
        for jp in JSON_DIR.glob('*.json'):
            try:
                item=json.loads(jp.read_text('utf-8')); name=str(item.get('name') or jp.stem)
                if name not in known and int(item.get('grid',0)) in GRID_SIZES:
                    item['name']=name; item.setdefault('source','preset' if name in BUILTIN_NAMES else 'custom'); self.items[name]=item; self.library['crosshairs'].append(item); known.add(name); added.append(name)
                    pp=PNG_DIR/(name+'.png')
                    if not pp.exists():
                        cells={(int(c['x']),int(c['y'])):str(c.get('color','#ffffff')) for c in item.get('cells',[])}; draw_crosshair(cells,int(item['grid']),item.get('outline','#000000'),1).save(str(pp),'PNG')
            except Exception: continue
        # Also notice PNGs manually copied into the saved crosshairs folder.
        for pp in PNG_DIR.glob('*.png'):
            if pp.stem in known: continue
            item=self._payload_from_png(pp)
            if item:
                self.items[item['name']]=item; self.library['crosshairs'].append(item); known.add(item['name']); added.append(item['name'])
        self._write_library(); self._cleanup_legacy_files(); self.refresh_all(); self._select_combo(self.active)
        self.scan_status.setText(f'Found {len(added)} new crosshair(s).' if added else f'No new crosshairs found. {len(known)} saved crosshair(s) available.') if hasattr(self,'scan_status') else None
        self._save_config()

    def delete_custom_crosshair(self,name):
        if name not in self.items: return
        item=self.items[name]; kind='pre-generated preset' if item.get('source')=='preset' else 'custom crosshair'
        answer=QtWidgets.QMessageBox.question(self,'Delete crosshair',f'Delete {kind} “{name}”?\nThis removes it from the local crosshair library and preview folder.')
        if answer!=QtWidgets.QMessageBox.Yes: return
        self.library['crosshairs']=[x for x in self.library.get('crosshairs',[]) if x.get('name')!=name]
        if item.get('source')=='preset': self.library.setdefault('deleted_presets',[]).append(name)
        self.items.pop(name,None); self.binds.pop(name,None)
        (PNG_DIR/(name+'.png')).unlink(missing_ok=True); (JSON_DIR/(name+'.json')).unlink(missing_ok=True); (JSON_DIR/(name+'.code.txt')).unlink(missing_ok=True)
        if self.active==name:
            remaining=self.sorted_crosshair_paths(); self.active=remaining[0].stem if remaining else ''; self.live_editing=False
        self._write_library(); self._save_config(); self.refresh_all(); self._select_combo(self.active); self.overlay.update()

    def refresh_all(self):
        self.preview_combo.blockSignals(True); self.preview_combo.clear()
        for path in self.sorted_crosshair_paths(): self.preview_combo.addItem(QtGui.QIcon(str(path)),path.stem,path.stem)
        self.preview_combo.blockSignals(False)
        for n,(content,grid) in self.grid_pages.items():
            while grid.count():
                item=grid.takeAt(0); w=item.widget()
                if w: w.deleteLater()
            row=col=0
            for path in self.sorted_crosshair_paths():
                payload=self.items.get(path.stem,{})
                if int(payload.get('grid',16))!=n: continue
                key=int(self.binds.get(path.stem,0) or 0); key_text=vk_name(key) if key else 'Not set'
                tile=PreviewTile(path.stem,path,self.is_custom_crosshair(path),key_text); tile.clicked.connect(self.activate); tile.delete_requested.connect(self.delete_custom_crosshair); tile.keybind_requested.connect(self.capture_crosshair_key); grid.addWidget(tile,row,col); col+=1
                if col>=5: col=0; row+=1
        self._select_combo(self.active)


    def capture_toggle(self):
        d=KeyCapture(self)
        if d.exec()==QtWidgets.QDialog.Accepted: self.toggle_vk=d.vk; self._sync_controls(); self._save_config()
    def _sync_controls(self):
        self.toggle_btn.setText(f'Toggle crosshair visibility: {vk_name(self.toggle_vk)}')
        self.scale_combo.setCurrentText(f'{self.scale}%'); self.size_combo.setCurrentText(str(self.base_size)); self.opacity_slider.setValue(self.transparency); self.opacity_label.setText(f'Transparency: {self.transparency}%')
    def capture_crosshair_key(self,name):
        d=KeyCapture(self)
        if d.exec()==QtWidgets.QDialog.Accepted:
            self.binds[name]=d.vk; self._save_config(); self.refresh_all()

    def live_update(self):
        self.live_editing=True
        if hasattr(self,'overlay'):
            self.overlay.update()
            if self.visible: self.overlay.show()


    def poll_keys(self):
        if os.name!='nt': return
        try:
            user=ctypes.windll.user32; keys=[self.toggle_vk]+[int(v) for v in self.binds.values() if v]
            for vk in set(keys):
                down=bool(user.GetAsyncKeyState(vk)&0x8000); was=self.edges.get(vk,False)
                if down and not was:
                    if vk==self.toggle_vk: self.visible=not self.visible; self.overlay.setVisible(self.visible); self.overlay.update(); self._save_config()
                    else:
                        for name,b in self.binds.items():
                            if int(b)==vk: self.activate(name); self.visible=True; self.overlay.show(); break
                self.edges[vk]=down
        except Exception: pass
    def closeEvent(self,e): self._save_config(); self.overlay.close(); e.accept()


def main():
    app=QtWidgets.QApplication(sys.argv); app.setApplicationName(APP_NAME); app.setWindowIcon(QtGui.QIcon(str(APP_ICON)));  w=MainWindow(); w.show(); w.overlay.setVisible(w.visible); w.overlay.update(); sys.exit(app.exec())

if __name__=='__main__': main()
