from dataclasses import dataclass, field


@dataclass
class MascotConfig:
    """
    单图果冻物理引擎的全局配置。
    pivot 钉在脚底中心：绘制时以图片底边中心为变换原点。
    """
    image_path: str = "assets/mascot.png"
    display_width: int = 220          # 渲染宽度（px）
    display_height: int = 230         # 渲染高度（按原图比例 3984:4172 ≈ 0.955）
    window_margin: int = 20           # 窗口比图片大，留给形变溢出的空间

    # 果冻物理参数
    jelly_stiffness: float = 18.0     # 角频率 ω（越大弹得越硬越快）
    jelly_damping: float = 5.5        # 阻尼系数 ζ（越大越快静止）
    jelly_initial_scale_y: float = 0.85   # 被击中瞬间压扁比
    jelly_initial_scale_x: float = 1.15   # 被击中瞬间拉宽比

    # 呼吸浮动参数
    breath_amplitude: float = 3.0     # 像素
    breath_freq: float = 0.4          # Hz


DEFAULT_CONFIG = MascotConfig()
