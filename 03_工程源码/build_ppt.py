"""重建本地答辩稿。依赖 python-pptx 1.0.2 和 Pillow。"""
from pathlib import Path
from PIL import Image,ImageFont
from pptx import Presentation
from pptx.util import Inches as I,Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR,PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn
import csv, json,sys
base=Path(__file__).resolve().parents[1]
A=json.loads((base/'03_工程源码/放样坐标/renders.json').read_text())
R={x[0]:x for x in list(csv.reader((base/'03_工程源码/放样坐标/Outpost_Construction_Coordinates.csv').open(encoding='utf-8-sig')))[1:]}
prs=Presentation(); W=40/3;H=7.5
prs.slide_width=I(W);prs.slide_height=I(H)
navy='0D1117';slate='151B26';ice='4CC9F0';rust='E06D3B';white='F0F4F8';grey='CBD5DF'
family='Microsoft YaHei'
def rgb(c):return RGBColor.from_string(c)
def font(r,sz,c,b=False):
 r.font.name=family;r.font.size=Pt(sz);r.font.bold=b;r.font.color.rgb=rgb(c)
 pr=r._r.get_or_add_rPr();pr.set('lang','zh-CN')
 ea=OxmlElement('a:ea');ea.set('typeface',family);pr.append(ea)
def page():
 global s,used,idx
 s=prs.slides.add_slide(prs.slide_layouts[6]);idx=len(prs.slides);used=[]
 fill=s.background.fill;fill.solid();fill.fore_color.rgb=rgb(navy)
def box(x,y,w,h,txt,sz=17,c=white,b=False,align='left',name='Text',fill=None,margin=0):
 ob=s.shapes.add_textbox(I(x),I(y),I(w),I(h));ob.name=name
 tf=ob.text_frame;tf.clear();tf.auto_size=None;tf.word_wrap=False;tf.vertical_anchor=MSO_ANCHOR.MIDDLE
 tf.margin_left=tf.margin_right=I(margin);tf.margin_bottom=tf.margin_top=0
 if fill:ob.fill.solid();ob.fill.fore_color.rgb=rgb(fill)
 for i,line in enumerate(txt.split('\n')):
  p=tf.add_paragraph() if i else tf.paragraphs[0]
  p.space_before=p.space_after=Pt(0);p.line_spacing=Pt(sz*1.34)
  p.alignment={'left':PP_ALIGN.LEFT,'right':PP_ALIGN.RIGHT,'center':PP_ALIGN.CENTER}[align]
  r=p.add_run();r.text=line;font(r,sz,c,b)
  path=Path('C:/Windows/Fonts/'+('msyhbd.ttc' if b else 'msyh.ttc'))
  if path.exists():
   width=ImageFont.truetype(str(path),int(sz*4)).getlength(line)/288
   if width>w-2*margin-.015:print('width',idx,round(width,3),round(w-2*margin,3),line)
 return ob
def pic(k,x,y,w,h,fx=.5,fy=.5):
 path=base/'02_答辩成果'/'正式光追图'/A[k]['name'];used.append(k)
 with Image.open(path) as im:ar=im.width/im.height
 obj=s.shapes.add_picture(str(path),I(x),I(y),I(w),I(h));obj.name=path.stem
 dest=w/h
 if dest<ar:obj.crop_left=(1-dest/ar)*fx;obj.crop_right=(1-dest/ar)*(1-fx)
 else:obj.crop_top=(1-ar/dest)*fy;obj.crop_bottom=(1-ar/dest)*(1-fy)
def top(section,title):
 box(.51,.20,10,.34,section,14,rust,True,name='Section')
 box(11.66,.2,1.15,.34,f'{idx:02} / 15',14,grey,False,'right',name='Folio')
 box(.48,.61,12.36,.72,title,32,white,True,name='Title')
def note(talk,logic,qa,src):
 tf=s.notes_slide.notes_text_frame;tf.clear()
 def line(txt,head=False):
  p=tf.paragraphs[0] if not tf.paragraphs[0].text and not len(tf.paragraphs)>1 else tf.add_paragraph()
  if not txt:return
  pp=p._p.get_or_add_pPr()
  if not head:pp.set('marL','240000');pp.set('indent','-190000')
  e=OxmlElement('a:buNone' if head else 'a:buChar')
  if not head:e.set('char','•')
  pp.append(e)
  r=p.add_run();r.text=txt;font(r,12,'151B26',head)
 line('讲稿与问答',True);line(talk);line(logic);line(qa);line('');line('');line('依据',True)
 for x in src.split('|'):line(x)
 line('Rhino Cycles 实景图　'+'、'.join(A[k]['name'] for k in used))
def notes(*a):note(*a)
def story(sec,title,k,points,fx=.5):
 page();top(sec,title)
 pic(k,.5,1.61,8.34,5.42,fx)
 for j,(head,body) in enumerate(points):
  y=1.78+j*1.78
  box(9.24,y,3.8,.42,head,18,ice,True,name='Panel heading')
  box(9.24,y+.55,3.81,.86,body,16,white)
def spread(sec,title,k,cap,sub,fy=.5):
 page();top(sec,title);pic(k,0,1.54,W,4.99,fy=fy)
 box(.50,6.68,4.04,.56,cap,18,ice,True)
 box(4.57,6.68,8.25,.56,sub,16,white,False,'right')
def pair(sec,title,k1,k2,one,two,tail):
 page();top(sec,title)
 for x,k,txt,c in [(.49,k1,one,ice),(6.78,k2,two,rust)]:
  pic(k,x,1.65,6.06,3.76);box(x,5.55,6.06,.48,txt,18,c,True)
 box(.49,6.32,12.34,.65,tail,17,white)
def cover(end=False):
 page();pic('09a' if end else '01',0,0,W,5.67,fy=.47 if end else .84)
 if end:
  box(.5,5.94,5.7,.92,'谢谢各位',40,white,True,name='Title')
  box(6.3,6.01,6.43,.60,'您想先看装甲开合，还是支腿放样？',20,ice,False,'right')
  box(6.3,6.73,6.43,.36,'欢迎现场提问与实操',14,grey,False,'right')
 else:
  box(.48,5.86,3.04,.9,'赤壤绿洲',48,white,True,name='Title')
  box(3.62,5.97,7,.83,'MARS OASIS',36,rust,True,name='Title EN')
  box(.52,6.84,9.7,.42,'基于 AGI 与 Rhino MCP 的可施工火星梦想家园',18,grey,name='Subtitle')
  box(10.15,6.82,2.66,.44,'答辩团队　________',14,grey,False,'right',name='Team')
cover()
notes('请先看画面下方的车位。一个刚完成舱外任务的人，要走多远，才能放下装备，坐到家人的餐桌旁？我们从这条路线讲起。','从南侧气闸进入主舱，再走到北侧花园。可施工性在本阶段指几何可定位、点表能复核。讲解时把工程设想与已完成的几何验证分开。','评委若问能否直接建造，请说明目前是概念设计和模型放样样例，仍需结构、生命保障与安全审查。','项目任务书与设计记录 003、005 第 1 至 3 节。')
page();top('居住目标','一座科考站，怎样成为长期生活的家？')
pic('05c',.5,1.57,12.33,4.15,fy=.57)
for j,(a,b) in enumerate([('生存','气闸分隔内外空间'),('生产','双棚分种作物'),('生活','双层连廊连通西翼'),('生态','水和养分各自回流'),('情感','树下留出六个座位')]):
 x=.50+j*2.49
 box(x,5.99,2.36,.48,a,19,ice,True,'center',fill=slate)
 box(x,6.47,2.36,.57,b,14,white,False,'center',fill=slate)
notes('脚下的通道原本可以再放一排培养管。我们缩短了中排，让人有地方站下来，看到植物，也看到穹顶之外的山。','这是生产与生活共享空间的一个取舍。五个目标分别对应舱内安全、食物和能源、起居、资源回用与情感联系。','问起少种了多少作物时，可以说明本阶段量出了平台和培养架的净距。产量仍取决于作物和运行工况。','设计记录 005 第 2、3 节及 006 第 2 节。|mod_greenhouse.py 中的 farm 布局。')
story('总体规划','闭合巡检环路串起四个作业区','02',[('北侧生产与科研','西北设科研与通信设施\n东北双棚靠近处理站'),('南侧货运与能源','西南独立设起降坪\n东南双塔接储能舱'),('三级交通','车道接主环，检修支路\n和归家步道各自分流')])
notes('图上方为北。先沿灰色环路走一圈，再看哪些支路只到设备就结束。这样能说明日常巡检和专用装卸如何共用道路。','主环中心线共 19 段，首尾均为 (−9, −16)。车道宽 2.50 米，主环宽 1.60 米，归家步道宽 1.45 米。任务书所列六处修复缺少逐段前后对照，不把它作为本轮验收数。','独立停机坪能否避免羽流影响？位置分离是初步措施，还需按具体着陆器计算扬尘和安全距离。共享气闸分支曾拆坪，本图采用保留坪的装甲版。','config.py 的 update_routes 与 survey_report.csv 中 EQ-LANDING-PAD。|设计记录 001 第 3 节、003 第 1 节。')
story('南侧气闸','从车位到门槛，人员与货物分开登舱','04',[('约 3.98 m 高差','步道起点标高 −0.627 m\n门槛标高 +3.350 m'),('人员走西侧','六级砌阶接转台\n再走 18 级铰接折梯'),('货物走东侧','短坡衔接升降台\n上层连桥直达气闸')],.56)
notes('请看宇航员脚后的第一段台阶。人员从停车台西侧下车，在转台转向，再走到门槛。右侧货物经独立升降台进入，不占用楼梯。','任务书中的 3.49 米和双跑折返梯属于前期方案。现状地形采样加 0.06 米铺装得 −0.626934 米，计至门槛为 3.976934 米。六级砌阶升 1.05 米，其余由两段铰接折梯承担。','气闸是否已经防尘保压？演示外门、密闭、内门顺序。除尘区属于工艺预留，密封、均压和升降台荷载还要验证。','mod_entrance.py 与 config.py 的 ENTRY。|v261221.01 模型中的入口地形射线与踏面标高。')
story('结构与部署','34 根外倾支腿逐一寻找地面落点','03',[('八边形主楼与六边形翼舱','斜切舱缘为挂点留位\n规则侧面便于拼接'),('外倾 12°','每根腿沿轴线求交\n脚垫顺应局部坡面'),('双层波纹管连廊','柔性接头预留相对位移\n分段法兰便于拆装')],.56)
notes('从左侧脚垫向上看。橙色是上缸，下面反光的是活塞杆。墙面之间的两段深色波纹管连接西翼与主楼。','借鉴 Halley VI 的架空和迁移思路。本设计选用外倾 12 度的独立支点，最短腿在花园，最长腿位于东穹顶。可拆接口与极地换景体现便携部署的设计意图。','评委若问是否耐压，应说明要按压差、壳厚和窗洞补强核算。最长支腿需校核屈曲与侧向约束，波纹套还要验证疲劳和泄漏。','设计记录 003 第 3 节，mod_legs.py 与 mod_core_modules.py。|英国南极调查局 Halley VI 介绍 https://www.bas.ac.uk/polar-operations/sites-and-facilities/facility/halley/')
story('资源循环','两座种植棚和微藻农场怎样共享资源？','05',[('热量与碳氧交换','规划用主舱余热供暖\n作物和微藻参与碳氧交换'),('水循环','水塔经处理站供水\n棚区和穹顶各设回路'),('有机质与无机盐','残株处理后再调配养分\n营养液单独过滤回流')],.57)
notes('前景两棚分种叶菜和块茎。看蓝色供回水怎样经过处理站，再看绿色营养液回路。远处架空穹顶内有独立的微藻培养架。','热、碳氧、有机质与无机盐、水是四个核算边界。采冰和余热回收属于外部补给与换热设想，已建几何明确表达了双棚和管线走向。','能否完全自给？还需逐日统计乘员消耗、暗期耗氧、盐分积累、回收率和损失。独立供氧与空气处理应另行保障。','设计记录 006 第 3、6 节及 config.py 的 NETWORK。|NASA 生命保障系统 https://www.nasa.gov/reference/environmental-control-and-life-support-systems-eclss/')
story('能源微电网','沿橙色电缆，从光伏双塔追到储能舱','05b',[('两塔四盘','单盘直径 8 m\n塔基中心相距 10.40 m'),('规划风光互补供电','光伏经汇流柜接储能舱\n再向住区和充电位配电'),('三色管线','橙色供电，蓝色供回水\n绿色输送营养液')],.62)
notes('先指右边的两个塔基，再沿橙线往左找到汇流柜和储能配电舱。塔基相差约 0.292 米，盘心从各自塔基算起高 10 米。','收纳有先后顺序。先径向收盘，再把横臂各缩回 2.40 米。北侧风机是互补电源设想。另有独立能源舱替换双塔的支线，其双路馈线仍共用汇流节点。','能维持几晚？需要先拿到逐时发电、关键负荷、储能可用容量及单路故障数据。模型只支持路径复核。','设计记录 005 第 3、4、6 节及 004 第 3、6 节。|放样表 EQ-SOLAR-N、EQ-SOLAR-S、EQ-STORAGE。')

pair('外置防护','同一座穹顶，采光与防护如何切换？','06a','06b','展开时，八道主肋之间保留采光面','全闭时，花瓣护板覆盖透明界面','穹顶花瓣、拱棚滑轨、连廊环箍和窗盾各自收放，外板与透明层之间留有间隙。')
notes('两张图保持同一相机。请先看中央穹顶，再看左边的连廊和舱窗。三个部位同时发生变化，动作方式各不相同。','装甲共 197 个网格。东穹顶展开时法向采样未遮挡约 71.17%。闭合测试中两穹顶 17,299 条采样射线均受阻，含 16 条由原接口遮挡。前板与内层留空借鉴惠普尔护盾。','能挡宇宙射线吗？几何覆盖只能说明可见方向的遮挡。撞击需验证速度与板材，辐射剂量需按材料面密度和粒子谱另算，不能由十几厘米空腔推出。','设计记录 003 第 1、3、6 节。|NASA 撞击防护 https://hvit.jsc.nasa.gov/shield-development/|NASA 辐射报告 https://ntrs.nasa.gov/citations/20220002905')
spread('地球记忆花园','北窗前，一棵树和一张六人餐桌','07','花园接在南北主轴尽端','树池与圆桌错开，坐在桌边仍能望见火星山脊。',.47)
notes('想象一下，结束一天工作后，大家把今天收获的果实放到桌子中间。窗外依旧是红色山地，树下的灯已经亮了。','六人圆桌直径 1.60 米，北窗约 2.96 米宽。花园可整舱拆卸，拆下时保留封口，点表从 57 项降为 50 项。','为何要给树留空间？树池让聚餐和观景共享一处位置。植物维护、水耗和过敏风险仍要评估，当前没有心理健康量化结果。','设计记录 006 第 2 至 4 节，003 第 3 节。|mod_garden.py 与 config.py 的 FURNITURE。')
story('深空星空起居厅','星空顶下，C 形沙发为旋梯留出通道','08',[('星环绕开旋梯','天顶灯环在西北角收弧\n玻璃墙上嵌入三组星图'),('163 道竖肋','暖光从沙发背槽透出\n环形通道最窄约 1 m'),('零明火壁炉','发光网格模拟水雾火焰\n冰蓝底环衬出悬浮感')],.51)
notes('这里是中央舱首层。抬头看灯环在右侧向内收，为西北旋梯留出楼板开口。暖光从沙发背后的格栅透出，壁炉底部则用冰蓝光表现悬浮。','客厅净高 3.45 米，灯环直径 5.649 米。绕行最窄采样约 0.995 米，南侧支路约 1.093 米。屋顶另有带望远镜的观星厅，可用 V15 访问。','水雾会不会结露？本模型以发光网格和点光表现火焰，没有燃烧和真实喷雾。若采用雾化装置，需同时验证露点、散热、回水和电气安全。','设计记录 002 第 2、3、6 节。首层机位以 View_Interior_Lounge 为基础调整。')
pair('极端工况','夜间留出观星口，沙尘暴来临时全闭','09a','09b','夜间半掩，暖光标出住区和入口','沙尘暴全闭，锁灯提示防护状态','同一机位切换环境和四类护甲。白昼恢复后，采光面重新展开。')
notes('先找左图的暖色窗带，再把视线移到右图相同位置。窗前已出现百叶护盾，东翼和主楼屋顶也都被护甲覆盖。','夜间关直射太阳，使用蓝色环境并提高灯光。沙尘模式降低日照并增强距离雾。现场按 09a、09b、01 即可切换。','是否已验证风暴安全？这组画面验证显示状态联动。积尘卡滞、百摄氏度级温差的热循环和风载均需专项校核。','设计记录 003 第 4、6 节及本次 oasis_views.py 的照明和姿态设置。')
page();top('工程放样','57 个放样点中，34 个记录支腿接地点')
pic('10',.5,1.62,6.97,4.84)
box(7.84,1.64,5.05,.45,'BM-0 与 ORIGIN 共用原点',19,ice,True)
box(7.84,2.24,5.05,.44,'支腿落点标高与轴向长度（m）',15,grey)
data=[['点号','标高 Z','长度 L']]+[[k,R[k][4],R[k][5]] for k in ['LEG-01','LEG-11','LEG-18','LEG-25','LEG-30']]
obj=s.shapes.add_table(len(data),3,I(7.84),I(2.9),I(4.98),I(3.36));obj.name='支腿放样实测值';tbl=obj.table
tbl.first_row=False;tbl.horz_banding=False
for j,cw in enumerate([1.36,1.82,1.80]):tbl.columns[j].width=I(cw)
for i,row in enumerate(data):
 for j,txt in enumerate(row):
  c=tbl.cell(i,j);c.fill.solid();c.fill.fore_color.rgb=rgb('263748' if not i else slate if i%2 else '19232E')
  c.margin_left=c.margin_right=I(.10);c.margin_bottom=c.margin_top=I(.01);c.vertical_anchor=MSO_ANCHOR.MIDDLE
  q=c.text_frame.paragraphs[0];q.alignment=PP_ALIGN.RIGHT if j else PP_ALIGN.LEFT
  rr=q.add_run();rr.text=txt;font(rr,14.5,ice if j==2 and i>=4 else white,not i or j==2)
  pr=c._tc.get_or_add_tcPr()
  for edge in ['L','R','T','B']:
   ln=OxmlElement('a:ln'+edge);ln.set('w','0');ln.append(OxmlElement('a:noFill'));pr.append(ln)
box(.5,6.7,12.3,.46,'最短的支腿在北花园，最长的在东穹顶。两处挂点标高相差 3.60 m。',17,white)
notes('左图的标注引线指向实际点位，右表保留六位小数。先找 LEG-30，再找 LEG-25。东穹顶挂点比北花园高一层，腿长差也受地形起伏影响。','57 项由基准 1、舱心 5、设备 17 和支腿 34 组成。逐点核对 Rhino 点或引线起点，最大差小于一微米。原表的伸缩量列由挂点到落点距离生成，实际是斜长 L。','表能否用于直接下料？这是概念模型的几何放样依据。油缸选型还要扣除固定段并考虑承载、调平余量与现场复测。','Outpost_Construction_Coordinates.csv 的 ORIGIN 与 LEG-01、11、18、25、30，单位米。原表来自 03_工程源码/建模脚本/survey_report.csv。|mod_survey.py 和 mod_legs.py。')
story('AGI 与 Rhino MCP','从一句改模要求到一张可复核的点表','05c',[('先约定修改范围','规划、建模与校核分工\n用图层和点号交接'),('再执行几何计算','MCP 调用 Rhino 脚本\n沿支腿轴线重求交点'),('最后逐行比对','挂点抬升 0.35 m 后\nLEG-25 增长约 0.359 m')])
notes('过程导览建议从微藻平台讲起。若希望把东翼再抬高，团队先约定挂点与地形，再让程序计算新的支点。这就是我们所说的 Prompt-to-Construction。','视频衔接时可先展示参数，再切到光追结果。当前包不含外部录像，现场可直接运行 raise_study.py。该脚本统一抬升 34 个挂点作比较，保留主模型。LEG-25 由 6.103232 变为 6.462004 米。','如何防止 AI 凭空编造点号？实际坐标来自 Rhino 射线求交。先校验基准表，再逐行记录原值、新值和差值，最后由人核对。','本次 raise_study.py、LEG_study_0.350m.csv 的 LEG-25。|六份模块设计记录与 mod_legs.py。')
page();top('现场演示','现场演示，你想先看哪一项？')
pic('06a',.50,1.59,6.58,5.42,.54)
for j,(a,b) in enumerate([('01    哪些窗户能关闭？','同机位切换展开、半掩和全闭。'),('02    沙尘暴来时，基地怎样响应？','从暖光夜景切到风暴，再恢复白昼。'),('03    如何找到最短的一根腿？','开启放样图层，定位花园的 LEG-30。'),('04    如果挂点再抬高 35 cm 呢？','另算 34 个落点，保留原始坐标表。')]):
 y=1.60+j*1.39
 box(7.43,y,5.40,.60,a,17,ice,True,fill=slate,margin=.14)
 box(7.43,y+.6,5.40,.58,b,15,white,fill=slate,margin=.14)
notes('请评委选择一个问题。打开v261221.01 版，运行 oasis_views.py。先输入 06a，然后依次输入 half、closed、open。切换 09a 和 09b 比较天气。','输入 10 看轴网，再输入 01 恢复。抬升用 raise_study.py 单独生成 CSV。扩建需求可在分享版副本中用 add_wing_module 指定空闲方向，人口到模块数仍需人工确定。','三秒能重新出图吗？这个目标针对局部操作。本次半掩、闭合、展开约 0.33、0.26、0.31 毫秒，抬升试算约 4.90 毫秒。仅计 Rhino 内部处理，光追另计。','oasis_views.py 与 raise_study.py 实测。分享版历史回归见设计记录 005 第 4 节。')
cover(True)
notes('我们从一辆车走到一张餐桌，又从一张餐桌回到水、电和每一根支腿。感谢各位，欢迎指定一个点号或一个天气场景。','可先调 07 看花园，再回 10 找花园下方的支腿。演示结束输入 01，回到主视角与白昼状态。','如果被问到下一步最重要的验证，可从最长支腿的稳定性、承压边界、独立生命保障与极端工况下的供能缺口中选一项说明。','本项目手册第七至九节及渲染清单。')
assert idx==15
prs.core_properties.title='赤壤绿洲 MARS OASIS'
prs.core_properties.author='赤壤绿洲项目组'
prs.core_properties.subject='火星梦想家园设计答辩'
out=Path(sys.argv[1]) if len(sys.argv)>1 else base/'02_答辩成果/答辩PPT/赤壤绿洲_重建.pptx'
out.parent.mkdir(exist_ok=True,parents=True)
prs.save(out);print(out,out.stat().st_size)


