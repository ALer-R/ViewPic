"""
ViewPic 2.0 — 工具基类 + 工具管理器 (Tool System)

设计模式：策略模式 (Strategy Pattern)
  每个工具是一个独立的类，实现 press/move/release/key 等接口。
  ToolManager 持有所有工具实例，根据当前激活的工具分发事件。

为什么用工具系统？
  如果用 if/elif 在 GraphicsView 中判断当前模式，代码会越来越臃肿。
  工具系统将每种交互模式封装为独立类，便于：
    - 添加新工具（只需新增一个类）
    - 切换工具（快捷键 V/H/Z/M）
    - 单元测试（每个工具可独立测试）

PS 工具映射（预留）：
  V — 移动工具 (MoveTool)
  H — 抓手工具 (HandTool)
  Z — 缩放工具 (ZoomTool)
  M — 测量工具 (MeasureTool)
"""
from PySide6.QtCore import QObject, Signal


class BaseTool(QObject):
    """
    工具抽象基类 — 所有工具继承此类并实现需要的方法。

    每个方法对应一种用户交互：
      press()   — 鼠标按下（开始操作）
      move()    — 鼠标移动（操作进行中）
      release() — 鼠标释放（结束操作）
      wheel()   — 滚轮滚动
      key_press/key_release — 键盘按键

    不需要的方法可以留空（pass），基类提供默认实现。
    """

    # ── 工具标识 ──
    name = "base"       # 工具名称（用于 ToolManager 查找）
    cursor = None       # 工具激活时的鼠标光标（Qt.CursorShape）

    # ── 信号 ──
    activated = Signal()    # 工具被激活
    deactivated = Signal()  # 工具被停用

    def activate(self, view):
        """
        工具被激活时调用。
        默认行为：设置鼠标光标。
        子类可重写此方法做额外初始化。
        """
        if self.cursor:
            view.setCursor(self.cursor)

    def deactivate(self, view):
        """
        工具被停用时调用。
        恢复默认箭头光标。
        """
        from PySide6.QtCore import Qt
        view.setCursor(Qt.CursorShape.ArrowCursor)

    # ── 鼠标事件接口（子类按需重写） ──

    def press(self, e, view):
        """鼠标按下 — e 是 QMouseEvent，view 是 VPView"""
        pass

    def move(self, e, view):
        """鼠标移动"""
        pass

    def release(self, e, view):
        """鼠标释放"""
        pass

    def double_click(self, e, view):
        """双击"""
        pass

    def wheel(self, e, view):
        """
        滚轮事件 — 默认行为是垂直滚动。
        缩放工具会重写此方法实现 Ctrl+滚轮缩放。
        """
        sb = view.verticalScrollBar()
        sb.setValue(sb.value() - e.angleDelta().y() // 3)

    def key_press(self, e, view):
        """键盘按下"""
        pass

    def key_release(self, e, view):
        """键盘释放"""
        pass


class ToolManager(QObject):
    """
    工具管理器 — 负责工具的注册、激活、切换和事件路由。

    使用方式：
      1. 创建管理器
      2. 注册所有工具
      3. 设置绑定的视图
      4. 调用 switch_to() 切换工具

    事件路由流程：
      VPView.mousePressEvent
        → 检查 tool_mgr.active
        → 调用 active.press(e, view)
        → 工具处理事件，可能改变状态（如开始拖动）

    设计要点：
      - 同一时间只有一个"活跃工具"
      - 切换工具时会自动调用旧工具的 deactivate() 和新工具的 activate()
      - 如果工具为 None，VPView 会使用默认行为
    """

    tool_changed = Signal(str)  # 工具切换时发射，参数为新工具名称

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tools = {}        # {name: BaseTool实例}
        self._active = None    # 当前活跃的工具实例
        self._view = None      # 绑定的 VPView

    @property
    def active(self):
        """当前活跃的工具实例（可能为 None）"""
        return self._active

    def register(self, tool):
        """
        注册工具。

        参数:
            tool: BaseTool 的子类实例
        """
        self.tools[tool.name] = tool

    def set_view(self, view):
        """设置绑定的视图（VPView），用于工具激活时设置光标"""
        self._view = view

    def switch_to(self, name):
        """
        切换到指定工具。

        流程：
          1. 如果有旧工具 → 调用 deactivate() 停用
          2. 查找新工具 → 调用 activate() 激活
          3. 发射 tool_changed 信号

        如果 name 不在已注册工具中，不做任何操作。
        """
        if name not in self.tools:
            return
        # 停用旧工具
        if self._active and self._view:
            self._active.deactivate(self._view)
        # 激活新工具
        self._active = self.tools[name]
        if self._view:
            self._active.activate(self._view)
        self.tool_changed.emit(name)

    def get(self, name):
        """获取已注册的工具实例（按名称查找）"""
        return self.tools.get(name)
