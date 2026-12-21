"""星际前哨站 | 世界右手坐标，+Y 北，+Z 上。"""
from itertools import combinations
from math import hypot, sqrt, pi, tan

UNIT = "m"
ORIGIN = (0.0, 0.0, 0.0)
TERRAIN_SIZE = 100.0
GRID_STEP = 10.0
TERRAIN_AMP = 1.2
CORE_LIMIT = 18.0
WIND_BAND = (25.0, 35.0)
DASH_PATTERN = (0.75, 0.45)
LAYERS = {
    "01_地形场景": (166, 90, 55),
    "02_液压支腿": (255, 165, 0),
    "03_核心舱体": (45, 120, 255),
    "04_柔性连廊": (175, 75, 220),
    "05_生态温室": (35, 190, 100),
    "06_外设基建": (220, 55, 70),
    "07_施工坐标": (0, 175, 190),
}
PREVIEW_LAYER = "07_施工坐标"
ACTIVE_SCENE = "mars"
SCENES = {"mars": ("火星红土", (166, 90, 55)), "polar": ("极地冰原", (198, 228, 245))}
NIGHT_WARM_MODE = False
LIGHTING = {False: {"mode": "day", "kelvin": 6500}, True: {"mode": "night", "kelvin": 3000}}
DECK_Z = 2.5
SIDE_LEN = 3.6
STOREY = 3.60
FLOOR_Z = DECK_Z + .85
LEVELS = {"CORE-01":3, "WING-01":2}
STAIR = dict(x=-2.04, y=2.04, radius=1.05, opening=1.12, risers=20, post=.105)
GAPS = {"WING-01":3.30, "WING-02":3.20, "GARDEN-01":3.80, "GH-01":4.20}
CORE_AP = SIDE_LEN/(2*tan(pi/8))
WING_AP = SIDE_LEN/(2*tan(pi/6))
WING_OFFSET = CORE_AP + WING_AP + GAPS["WING-01"]
DOME_R = 4.
DOME_X = CORE_AP + GAPS["GH-01"] + DOME_R
CABINS = {
    "CORE-01": ((0.0, 0.0, DECK_Z), 4.70),
    "WING-01": ((-WING_OFFSET, 0.0, DECK_Z), SIDE_LEN),
    "WING-02": ((0.0, -(CORE_AP+WING_AP+GAPS["WING-02"]), DECK_Z), SIDE_LEN),
    "GH-01": ((DOME_X, 0.0, DECK_Z+STOREY), DOME_R),
}
CORRIDORS = [("CORE-01", "WING-01"), ("CORE-01", "WING-02"), ("CORE-01", "GH-01")]
LEGS_SPEC = dict(tilt_deg=12.0, projection="Raycast", distribution="uniform",
                 outputs=("Xi", "Yi", "Zi", "ΔHi"))
ROVER_SIZE = (6.0, 5.0)
EQUIPMENT = {
    "EQ-WIND-01": ((-10.0, 28.0, 0.0), 4.5),
    "EQ-WIND-02": ((10.0, 28.0, 0.0), 4.5),
    "EQ-SABATIER": ((-19.0, 15.0, 0.0), 3.5),
    "EQ-WATER": ((19.0, 15.0, 0.0), 3.0),
    "EQ-ROVER": ((0.0, -19.5, 0.0), 3.5),
    "EQ-DRONE": ((-17.0, -14.0, 0.0), 3.5),
}
_diag = sqrt(0.5)
DIRECTIONS = {"N": (0, 1), "NE": (_diag, _diag), "E": (1, 0),
              "SE": (_diag, -_diag), "S": (0, -1), "SW": (-_diag, -_diag),
              "W": (-1, 0), "NW": (-_diag, _diag)}
EXTRA_WINGS = []


def distance(p, q=ORIGIN):
    return hypot(p[0] - q[0], p[1] - q[1])


def validate(wind_center_only=False):
    items = {**CABINS, **EQUIPMENT}
    gaps, errors = [], []
    for (a, (p, r)), (b, (q, s)) in combinations(items.items(), 2):
        gap = distance(p, q) - (r + s)
        gaps.append(gap)
        if gap < 0:
            errors.append(f"{a}/{b} {gap:.6f} m")
    for key, (p, r) in CABINS.items():
        if distance(p) + r >= CORE_LIMIT:
            errors.append(key + " 主舱区越界")
    for key, (p, r) in EQUIPMENT.items():
        margin = 0 if wind_center_only else r
        if key.startswith("EQ-WIND") and (p[1] <= ORIGIN[1] or
                distance(p) - margin < WIND_BAND[0] or distance(p) + margin > WIND_BAND[1]):
            errors.append(key + " 风电区越界")
    return len(gaps), min(gaps), errors


def add_wing(direction):
    """扩建并登记连廊。失败时不改变配置。"""
    direction = direction.upper()
    if direction not in DIRECTIONS or direction in ("W", "S", "E", "N") or direction in EXTRA_WINGS:
        raise ValueError("无效或已占用方位 " + direction)
    dx, dy = DIRECTIONS[direction]
    x, y, z = CABINS["CORE-01"][0]
    p = (x + dx * WING_OFFSET, y + dy * WING_OFFSET, z)
    if distance(p) + SIDE_LEN >= CORE_LIMIT:
        raise ValueError("扩建越界")
    extra = {key:(s["center"],s["radius"]) for key,s in ENRICHMENT.items()}
    for name, (q, radius) in {**CABINS, **EQUIPMENT, **extra}.items():
        if distance(p, q) < radius + SIDE_LEN:
            raise ValueError("扩建冲突 " + name)
    key = f"WING-{len(EXTRA_WINGS)+3:02d}"
    CABINS[key] = (p, SIDE_LEN)
    EXTRA_WINGS.append(direction)
    CORRIDORS.append(("CORE-01", key))
    return key


# 阶段 2。几何尺寸均为米。图层按既有项目顺序绑定。
STAGE_LAYERS = dict(zip(("terrain", "legs", "core", "corridors", "greenhouse"), LAYERS))
CORE_ID, GH_ID = "CORE-01", "GH-01"
TERRAIN_SPEC = dict(cells=60, seed=913, rocks=35, rock_radius=(0.25, 0.92),
                    waves=((0.13, 0.09, 0.0, 1.0), (-0.21, 0.16, 1.1, 0.55),
                           (0.32, 0.37, 2.1, 0.21), (0.65, -0.41, 0.4, 0.09)))
MODULE_SPEC = dict(sides=(8, 6), height=STOREY, bevel=0.35, window=(2.28, 1.05),
                   frame=0.105, depth=0.085, corner=0.22, eye=0.105,
                   latch=(0.16, 0.12, 0.32), inset=0.27)
LEGS_SPEC.update(counts=(8, 6, 8), inset=0.55, sleeve=0.17, piston=0.105,
                 joint=0.214, foot=0.46, sole=0.11, split=0.54, segments=16)
CORRIDOR_SPEC = dict(folds=12, inner=1.10, outer=1.22, flange=1.32, thickness=0.16,
                     seal=0.045, height=1.80, corner=.45, walkway=1.60, throat=1.16)
GREENHOUSE_SPEC = dict(level=2, base=0.24, rim=0.52, strut=0.033, puff=0.075,
                       rows=3, spacing=1.65, shelves=(0.66, 1.49), tray=0.77,
                       reserve=.39, center_start=1.17, platform=.98, tube_radius=.115,
                       tube_bottom=.38, tube_top=1.91, pitch=.32, rail=.055)
VIEW_SPEC = dict(direction=(1.12, -1.55, 0.92), distance=3.25, lens=51.0)
STAGE_TOL = 0.001
TIME_LIMIT = 3.0
# RGB，透明度，光泽度 (0..1)
POLAR_ROCK = (133, 166, 184)
MATERIALS = {
    "soil": (SCENES[ACTIVE_SCENE][1], 0, 0.02),
    "rock": ((113, 64, 46), 0, 0.07),
    "grp": ((251, 252, 255), 0, 0.18),
    "carbon": ((40, 51, 65), 0, 0.26),
    "steel": ((166, 182, 193), 0, 0.68),
    "trim": ((232, 103, 33), 0, 0.29),
    "port": ((39, 88, 116), 0.08, 0.85),
    "bellows": ((94, 108, 123), 0, 0.19),
    "film": ((167, 222, 244), 0.74, 0.68),
    "glass": ((188, 241, 246), 0.80, 0.80),
    "liquid": ((12, 188, 109), 0.08, 0.43),
    "plant": ((72, 160, 58), 0, 0.12),
    "lamp": ((255, 192, 104), 0, 0.2),
}
LIGHTING[False]["emission"] = (72, 48, 19)
LIGHTING[True]["emission"] = (255, 157, 61)

# 阶段 3。外设尺寸以各自放样中心为局部基准。
EQUIPMENT_LAYER = next(name for name in LAYERS if name not in (*STAGE_LAYERS.values(), PREVIEW_LAYER))
EQUIPMENT_TYPES = dict(zip(EQUIPMENT, ("wind", "wind", "sabatier", "water", "rover", "drone")))
EQUIPMENT_SPEC = {
    "wind": dict(height=13.2, pad=1.32, blades=3, turns=0.36, rotor=2.08),
    "sabatier": dict(vessel=1.48, elevation=2.65, spread=2.12, feet=4),
    "water": dict(height=7.6, spread=2.25, sluice=1.15, louvers=9),
    "rover": dict(size=ROVER_SIZE, body=(1.72, 2.65, 0.62), charger_x=2.30),
    "drone": dict(shell=(2.55, 2.0, 1.60), bay_y=-1.02, pad_y=1.56, pad=1.42),
    "foundation": dict(ray_margin=2.0, socket=0.08, segments=20, slab=0.18, step=0.25),
}
SURVEY_SPEC = dict(axis=16.0, cross=0.30, leader=0.40, leg_label=0.23, digits=2)
MATERIALS["rover_glass"] = MATERIALS["port"]
WARM_GLASS = (255, 187, 96)
AMBIENT = {"mars": (76, 62, 52), "polar": (82, 97, 119), "night": (7, 11, 23)}

# 展开直径与盘心标高已定，其余尺寸是可调的布置参数。
PV = dict(x=28., y=-18., gap=2.40, radius=4., height=10., inset=.80,
          stroke=2.40, tilt=20., petals=16, collector=(16.,-16.35))
PV_MODES = ("展开","收盘","停放")
PV_MODE = PV_MODES[0]
PV_KEYS = ("EQ-SOLAR-N","EQ-SOLAR-S")
ENRICHMENT = {
    **{key:dict(kind="tower", sign=sign, radius=2*PV["radius"]+PV["inset"],
               center=(PV["x"],PV["y"]+sign*(PV["radius"]+PV["gap"]/2),0.))
       for key,sign in zip(PV_KEYS,(1,-1))},
    "SUB-BRICK-01": dict(kind="brick",center=(-19.,-27.25,0.),radius=2.65),
    "EQ-LANDING-PAD": dict(kind="landing", center=(-28.,-22.,0.), radius=5.5),
    "SUB-CARGO-01": dict(kind="cargo", center=(-19.,-24.,0.), radius=2.5),
    "SUB-LAB-01": dict(kind="lab", center=(-19.,3.5,0.), radius=3.0),
    "EQ-COMMS": dict(kind="comms", center=(-27.,9.,0.), radius=2.0),
}
PATHS = {
    "交通轴 A": (2.2, ((0.,-12.5),(0.,-19.5),(-11.,-18.),(-17.,-14.),(-23.,-20.5))),
    "能源通道 B": (1.9, ((0.,-19.5),(11.,-19.),(15.5,-18.))),
    "东侧巡检路 C": (1.6, ((8.,-4.),(16.,6.),(19.,12.5))),
    "西侧巡检路 C": (1.6, ((-12.5,1.5),(-16.5,3.5),(-19.,11.5))),
}
LANDSCAPE = dict(seed=8341, craters=10, rocks=30, sample=1.0, lift=.06,
                 clearance=.10, marker_spacing=4, detail_radius=(16.,39.),
                 camera=(-.49,-.78,1.18), view="V1_全景鸟瞰")
MATERIALS.update({
    "paving": ((129,119,108),0,.12),
    "rim": ((142,89,63),0,.04),
    "scree": ((99,73,64),0,.05),
    "solar": ((24,52,98),0,.82),
    "cell": ((47,89,143),0,.58), "azure": ((101,186,205),0,.5),
    "brick": ((184,83,44),0,.1), "clay": ((217,128,71),0,.12),
    "cloth": ((49,105,102),0,.05), "ivory": ((246,237,212),0,.12),
    "screen": ((18,42,63),0,.57), "mist": ((111,179,196),.62,.72),
    "concrete": ((166,157,143),0,.11),
    "nav": ((107,255,199),0,.4),
})


def path_clearance(p):
    """返回 XY 到最近道路边缘的有符号距离。"""
    gaps = []
    for width,points in PATHS.values():
        for (ax,ay),(bx,by) in zip(points,points[1:]):
            dx,dy = bx-ax,by-ay
            t = min(1.,max(0.,((p[0]-ax)*dx+(p[1]-ay)*dy)/(dx*dx+dy*dy)))
            gaps.append(hypot(p[0]-ax-t*dx,p[1]-ay-t*dy)-width/2)
    return min(gaps)

# 赤壤绿洲 | 室内标高、独立接口、设施及巡检网
GARDEN_ID = "GARDEN-01"
GARDEN_INSTALLED = True
AIRLOCK = "参观"
HIGHLIGHT = None
LEG_BASE = {CORE_ID:1,"WING-01":9,"WING-02":15,GH_ID:21,GARDEN_ID:29}
FURNITURE = dict(tree=(-1.24,1.36), table=(.80,.42), crate=(2.27,-1.02), seats=6, diameter=1.60)
NEW_SITES = {
    "FARM-01": ((4.7,18.5,0.),(3.4,5.)),
    "FARM-02": ((10.3,18.5,0.),(3.4,5.)),
    "EQ-TREATMENT": ((11.8,12.5,0.),(2.4,2.4)),
    "EQ-STORAGE": ((9.,-15.7,0.),(3.2,2.4)),
}
DOOR_Y = CABINS["WING-02"][0][1]-WING_AP
ENTRY = dict(foot=(-5.32,DOOR_Y-3.28), width=1.22, landing=DOOR_Y-1.02,
             lift=(3.27,DOOR_Y-1.02), lift_size=(1.60,1.70), exit_y=.27,
             rise=.175, masonry=6, tread=.27, threshold_half=1.12)
COLORS = {"power":(255,122,22),"water":(38,172,255),"nutrient":(74,226,105)}
MATERIALS.update({
    'oak':((181,114,64),0,.18),'bark':((104,67,45),0,.12),
    'sage':((110,163,87),0,.12),'leaf':((44,111,72),0,.1),
    'grain':((228,184,97),0,.2),'linen':((226,211,172),0,.09),
    'deck':((127,141,149),0,.12),'fruit':((219,67,31),0,.35),
    'skylight':((198,222,228),.89,.34),
    **{k:((113,125,135),0,.42) for k in COLORS},
    **{k+'_band':(rgb,0,.32) for k,rgb in COLORS.items()},
})

def set_garden(enabled):
    global GARDEN_INSTALLED
    GARDEN_INSTALLED = bool(enabled)
    pair = (CORE_ID,GARDEN_ID)
    if enabled:
        x,y,z = CABINS[CORE_ID][0]
        CABINS[GARDEN_ID] = ((x,y+CORE_AP+WING_AP+GAPS[GARDEN_ID],z),SIDE_LEN)
        if pair not in CORRIDORS:
            CORRIDORS.append(pair)
    else:
        CABINS.pop(GARDEN_ID,None)
        if pair in CORRIDORS:
            CORRIDORS.remove(pair)

set_garden(True)

def update_routes():
    """闭合主线与独立检修支线。道路端点随外设中心移动。"""
    def offset(key,x,y):
        p = EQUIPMENT[key][0]
        return p[0]+x,p[1]+y
    loop = ((-9.,-16.),(-7.,-16.),(-6.85,-20.),(-4.6,-23.4),(4.6,-23.4),(12.,-22.),
            (12.,-12.),(20.,-8.),(20.,7.),(14.4,10.),(14.4,14.85),
            (13.5,16.),(13.5,22.9),(-13.,22.9),(-14.,16.),(-14.,9.),
            (-16.05,5.),(-16.05,-7.),(-12.,-12.),(-9.,-16.))
    PATHS.clear()
    PATHS["巡检环路"] = (1.6,loop)
    PATHS.update({
        "归家": (1.45,(offset("EQ-ROVER",-3.,ENTRY["exit_y"]),(-5.32,-19.23),ENTRY["foot"])),
        "车道": (2.5,((0.,-23.4),offset("EQ-ROVER",0.,-2.94))),
        "装卸": (1.45,((6.,-23.),(5.35,-17.),(ENTRY["lift"][0],-16.35),
                   (ENTRY["lift"][0],ENTRY["lift"][1]-ENTRY["lift_size"][1]/2))),
        "农业": (1.6,((14.4,14.85),(7.5,14.85),(7.5,16.))),
        "水塔": (1.6,((14.4,14.85),offset("EQ-WATER",-2.3,0.))),
        "风机西": (1.6,((-10.,22.9),offset("EQ-WIND-01",0.,-1.35))),
        "风机东": (1.6,((10.,22.9),offset("EQ-WIND-02",0.,-1.35))),
        "合成": (1.6,((-14.,16.),offset("EQ-SABATIER",2.6,0.))),
        "机库": (1.6,((-12.,-12.),offset("EQ-DRONE",1.65,1.5))),
        "起降": (1.6,((-9.,-16.),(-13.,-19.),(-21.,-19.),(-23.2,-20.5))),
        "仓储": (1.6,((-19.,-19.),(-19.,-22.2))),
        "科研": (1.6,((-16.05,5.),(-17.,4.))),
        "通信": (1.6,((-14.,9.),(-25.7,9.))),
        "光伏": (1.6,((12.,PV["y"]),(PV["x"],PV["y"]))),
        "制砖": (1.35,((-15.,-19.),(-15.,-27.25),(-16.65,-27.25))),
        "储能": (1.6,((12.,-15.7),(10.6,-15.7))),
        "处理站": (1.4,((11.8,14.85),(11.8,13.7))),
    })
update_routes()


# 管线控制点。字符串表示随动接口，数字对为平面转折点。
NETWORK = {
    "power":[("collector","EQ-STORAGE"),
             *((k,(PV["collector"][0],ENRICHMENT[k]["center"][1]),"collector") for k in PV_KEYS),
             ("EQ-STORAGE",(7.,-13.),(5.4,-7.),(3.,-3.),"core"),
             ("EQ-STORAGE",(7.,-18.54),"charger"),
             ("EQ-STORAGE",(14.,-10.),(18.6,-6.),(18.6,7.5),(12.,10.),"EQ-TREATMENT","east","west")],
    "water":[("EQ-WATER",(15.8,13.1),"EQ-TREATMENT"),("EQ-TREATMENT",(12.8,14.1),(12.8,20.7),
             "east","west"),("EQ-TREATMENT",(10.,9.),"dome"),
             ("west",(4.7,21.68),(13.05,21.68),(13.05,12.2),"EQ-TREATMENT"),
             ("dome",(9.7,9.2),(11.25,11.),"EQ-TREATMENT")],
    "nutrient":[("mix",(11.,14.),(8.77,15.4),(8.77,20.15),(6.21,20.15),(6.21,17.94)),
                ((6.21,17.94),(5.36,17.94),(5.36,20.45),(9.66,20.45),(9.66,15.66),
                 (11.24,14.),"filter","mix")],
}


VIEWS = [
    ("V1_全景鸟瞰",(-32.,-60.,71.),(-1.8,-.8,1.1),31.),
    ("V2_南门归家",(-10.1,-26.,6.43),(-1.54,-14.85,1.86),28.),
    ("V3_南北主轴",(0.,-12.12,4.93),(0.,6.,4.85),26.),
    ("V4_地球记忆花园",(0.,7.89,4.96),(0.,11.8,4.46),21.),
    ("V5_东北农业",(17.,7.,9.),(8.,17.,1.6),32.),
    ("V6_双翼光伏塔",(41.,-40.,25.),(PV["x"],PV["y"],7.),31.),
    ("V7_制砖工坊",(-15.4,-32.4,3.95),(-19.,-26.45,1.54),29.),
    ("V8_首层健身",(-.28,-2.87,4.96),(2.2,.48,4.25),22.),
    ("V9_西翼餐厨",(-7.97,-.24,4.96),(-11.7,.24,4.21),21.),
    ("V10_西翼卧室",(-WING_OFFSET-.69,-2.66,8.43),(-WING_OFFSET-1.88,-.26,7.78),18.),
    ("V11_西翼卫浴",(-WING_OFFSET+1.31,1.036,8.47),(-WING_OFFSET+1.44,2.4,7.96),13.),
    ("V12_学习创作",(-.54,.6,8.53),(0.,-3.,7.66),20.),
    ("V13_穹顶中央",(DOME_X-2.56,0.,8.43),(DOME_X+.6,0.,8.39),18.),
    ("V14_影音客厅",(-2.15,-1.4,12.1),(3.1,.3,11.48),24.),
    ("V15_星空客厅",(1.42,-3.26,15.8),(-.66,.24,15.37),19.),
    ("V16_西北旋梯",(.54,-.96,4.86),(-2.,2.,5.4),21.),
    ("V17_双层连廊",(-17.,-32.,20.),(-1.,.2,8.),32.),
    ("V18_东西步道",(-WING_OFFSET+.21,0.,8.51),(DOME_X,0.,8.06),32.),
    ("V19_仰望穹顶",(DOME_X,0.,8.51),(DOME_X+.18,0.,10.29),16.),
]
