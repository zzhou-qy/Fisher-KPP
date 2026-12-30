"""读取现有实验产物，生成供导师审阅的阶段报告。"""
import csv
import json
from pathlib import Path

from docx import Document
from docx.shared import Inches, Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '阶段汇报'
OUT.mkdir(exist_ok=True)
wave = json.loads((ROOT / 'outputs/wave/summary.json').read_text(encoding='utf-8'))
def rows(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))
params = rows('outputs/parameters/parameters.csv')
conv = rows('outputs/convergence/convergence.csv')
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(1.9), Cm(1.9)
sec.left_margin, sec.right_margin = Cm(2.2), Cm(2.2)
sec.header_distance, sec.footer_distance = Cm(0.8), Cm(0.8)
for name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Caption']:
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    style.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), '宋体')
    style.font.color.rgb = RGBColor(0,0,0)
    style.paragraph_format.space_after = Pt(6)
doc.styles['Normal'].font.size = Pt(10.5)
doc.styles['Normal'].paragraph_format.line_spacing = 1.15
doc.styles['Title'].font.size = Pt(19)
doc.styles['Heading 1'].font.size = Pt(15)
doc.styles['Heading 2'].font.size = Pt(12)
for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
    border.set(qn('w:val'), 'nil')
header = sec.header.paragraphs[0]
header.text = '毕业论文阶段进展汇报'
header.runs[0].font.size = Pt(9)
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('第 ')
field = OxmlElement('w:fldSimple'); field.set(qn('w:instr'), 'PAGE'); footer._p.append(field)
footer.add_run(' 页')
doc.core_properties.title = 'Fisher–KPP 方程的行波解与最小波速：阶段进展汇报'
doc.core_properties.author = '周乾雨'

def p(text, style=None):
    return doc.add_paragraph(text, style)
def heading(text):
    doc.add_heading(text, level=1)
def page(title):
    doc.add_page_break(); heading(title)
def table(headers, data):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'
    for c, text in zip(t.rows[0].cells, headers):
        c.text = str(text)
        for r in c.paragraphs[0].runs: r.bold = True
    pr = t.rows[0]._tr.get_or_add_trPr()
    repeat = OxmlElement('w:tblHeader'); pr.append(repeat)
    for values in data:
        for c, text in zip(t.add_row().cells, values):
            c.text = str(text)
    for row in t.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.paragraph_format.space_after = Pt(3)
                para.paragraph_format.space_before = Pt(3)
                for run in para.runs: run.font.size = Pt(9)
    return t
def figure(path, caption, width=5.8):
    para = doc.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(0)
    para.add_run().add_picture(str(ROOT / path), width=Inches(width))
    para.paragraph_format.keep_with_next = True
    cap = p(caption, 'Caption'); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in cap.runs: run.font.size = Pt(9)
def mathline(tokens):
    para = doc.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    math = OxmlElement('m:oMath')
    def run(parent, text):
        r = OxmlElement('m:r'); t = OxmlElement('m:t'); t.text = text; r.append(t); parent.append(r)
    for token in tokens:
        if isinstance(token, tuple):
            ss = OxmlElement('m:sSub'); base = OxmlElement('m:e'); sub = OxmlElement('m:sub')
            run(base, token[0]); run(sub, token[1]); ss.append(base); ss.append(sub); math.append(ss)
        else: run(math, token)
    para._p.append(math)

doc.add_heading('Fisher–KPP 方程的行波解与最小波速', 0)
p('毕业论文阶段进展汇报（供指导教师审阅）', 'Subtitle')
p('学生：周乾雨    指导教师：顾红    汇报日期：2026年12月30日')
heading('一、阶段概况与研究任务')
p('目前已完成 Python 数值研究框架，运行了阶跃初值传播、五组参数对照及网格加密实验。基准实验的有限时间波速估计为 1.920990，理论最小波速为 2，相对偏差为 3.9505%；固定时刻数值解的两次观测收敛阶为 1.9159 和 2.0439。现阶段结果支持程序继续用于后续研究，尚不能据此认定渐近波速验证已经完成。')
table(['任务书要求', '当前完成情况'], [
    ['理论分析约占70%', '已明确行波代换、相平面及最小波速的研究主线；完整证明与综述待写。'],
    ['数值实验约占30%', '已完成显式差分、水平集追踪、波速拟合、参数对照与解误差收敛实验。'],
    ['8000—10000字，5—6幅图表，代码与参数表', '已形成代码、论文提纲和数值产物；本报告为阶段汇报，非论文终稿。']])
doc.add_heading('模型与计算方法', 2)
mathline([('u','t'), ' = D', ('u','xx'), ' + ru(1 − u),    D > 0, r > 0'])
p('理论部分拟通过行波代换，将原方程化为行波常微分方程，并分析连接两个平衡点的异宿轨。最小波速取任务书给出的 2√(rD)，本报告仅将其作为数值比较基准；特征根条件之外的全局存在性论证仍需补充。')
p('数值部分采用时间向前 Euler 与空间二阶中心差分。为保持解的非负性及上界，时间步长不超过 1/(2D/Δx²+r) 的 0.8 倍，并调整步数以恰好到达终止时间。左端固定为1，右端固定为0，阶跃初值在 x≤0 时取1，其余取0。')
p('项目位置：E:\\Graduation Project。运行入口：python run.py --experiment all。参数、原始轨迹、解快照和图表均已保存，可复现实验。')

page('二、阶跃初值传播与有限时间波速')
p(f"基准设置：D=r=1，空间区间[−60,180]，Δx={wave['actual_dx']:.2f}，实际Δt={wave['actual_dt']:.8f}，终止时间T=50。追踪u=0.5的向下穿越位置，作线性插值，并在t∈[30,50]内回归估计速度。")
figure('outputs/wave/wave_profiles.png', '图1  不同时刻的波前剖面', 4.8)
figure('outputs/wave/trajectory.png', '图2  水平集轨迹及后期时间窗口的线性拟合', 4.8)
p(f"拟合波速为{wave['speed']:.6f}，理论最小波速为2，相对偏差为{wave['relative_error']*100:.4f}%，拟合R²={wave['r_squared']:.8f}。图1显示波前向右推进；图2显示所选后期窗口内的轨迹接近直线。")
p('需要进一步区分有限时间效应、离散误差与边界影响。较高的R²仅表示该窗口内轨迹接近直线，不能证明已经达到渐近传播速度。后续应延长观测时间并扩大计算域，再改变网格和拟合窗口进行比较。')

page('三、扩散与反应参数对照')
p('选取五组扩散系数D与反应系数r。以√(D/r)缩放计算域和空间步长，以1/r缩放观测时间，使各组实验使用相同的无量纲设置。下表速度与理论值均使用各自原变量单位。')
table(['D', 'r', '数值波速', '理论最小波速', '相对偏差'], [
    [f"{float(row['D']):g}", f"{float(row['r']):g}", f"{float(row['speed']):.6f}",
     f"{float(row['theory']):.6f}", f"{float(row['relative_error'])*100:.4f}%"] for row in params])
p('表1  五组参数下的有限时间波速对照', 'Caption')
figure('outputs/parameters/parameter_speeds.png', '图3  数值波速与理论最小波速的参数对照', 5.8)
p('在上述设置下，D或r增大时，数值速度与理论基准均按相应尺度增加。五组相对偏差基本相同，这是无量纲网格和观测时间保持一致的结果；这些数据主要检验参数尺度关系，不能视为五次独立的渐近速度收敛验证。')
p('原始对照数据位于outputs/parameters/parameters.csv，各组实际空间步长、时间步长及回归窗口同时保存在该表和各子目录的summary.json中。')

page('四、网格加密与固定时刻解误差')
p('为减少阶跃间断对误差阶观测的干扰，本实验独立采用光滑初值1/(1+exp(x))，D=r=1，空间区间[−20,20]，终止时间T=1。使用Δx=0.025的细网格数值解作为参考，在嵌套网格节点上比较解。')
table(['Δx', '实际Δt', '离散L²误差', '最大模误差', '观测阶'], [
    [f"{float(row['dx']):.3f}", f"{float(row['dt']):.8f}", f"{float(row['l2_error']):.6e}",
     f"{float(row['linf_error']):.6e}", '—' if not row['observed_order'] else f"{float(row['observed_order']):.4f}"] for row in conv])
p('表2  网格加密后的误差与相邻网格观测阶', 'Caption')
figure('outputs/convergence/convergence.png', '图4  固定时刻离散L²误差及二阶参考线', 5.8)
p('离散L²误差按“网格步长乘以各节点误差平方之和，再开平方”计算；相邻网格的误差比与步长比取对数后相除，得到观测阶。空间加密时，时间步长同步按空间步长的平方量级减小。')
p('两次观测阶约为1.916和2.044，与联合细化下约二阶的表现一致。时间离散本身仍为一阶；此实验衡量固定时刻的解误差，并未检验波速误差的收敛阶。细网格参考解仍含误差，后续可进一步加密参考网格检查结果敏感性。')

page('五、验证情况、后续工作与请教事项')
doc.add_heading('已完成的程序验证', 2)
p('已运行全部三类实验。轻量数值检查通过：步长约束、解保持在[0,1]范围内、阶跃初值的空间单调性、波前向右传播、水平集插值，以及网格加密后误差减小且观测阶接近2。上述检查用于发现实现错误，不替代数值方法的理论证明。')
doc.add_heading('下一阶段工作', 2)
table(['工作方向', '拟完成内容'], [
    ['理论论证', '完成行波ODE、平衡点分类、异宿轨分析；区分特征根必要条件与全局存在性论证。'],
    ['波速验证', '延长时间并扩大空间区间；改变拟合起止时间、网格及计算域，检查波速估计的敏感性。'],
    ['传播理论', '核实紧支初值传播定理的假设，分别说明其与半轴阶跃初值实验的关系。'],
    ['论文写作', '核实参考文献，撰写综述及理论章节，补充相图，按学校模板整理正文、图表与附录。']])
doc.add_heading('拟请指导教师把关的事项', 2)
p('1. 行波存在性部分以证明思路配合可靠文献引用展开，是否符合本课题的理论深度要求。')
p('2. 收敛阶验证采用本报告的固定时刻解误差实验是否满足要求，是否还需增加波速误差实验。')
p('3. 对目前约3.95%的有限时间波速偏差，是否有建议的精度目标、观测时间或论证重点。')
doc.add_heading('材料与数据依据', 2)
p('[1]《论文题目信息整理_Fisher-KPP方程的行波解与最小波速.docx》，项目“论文题目”目录。用于课题名称、任务目标、师生信息及理论比较基准。')
p('[2] 项目实验数据：outputs/wave/summary.json、trajectory.csv、solution.npz；outputs/parameters/parameters.csv；outputs/convergence/convergence.csv及setup.json。本报告图1—图4及表1—表2均来自本次已生成产物。')
p('[3] 项目实现：src/fisher_kpp/solver.py、experiments.py；验证入口：checks/smoke_check.py；论文结构建议：docs/thesis_outline.md。')
p('说明：本报告仅汇总当前阶段成果，未将未完成的理论证明和待开展实验列为已完成工作。')

path = OUT / 'Fisher-KPP方程_毕业论文阶段进展汇报.docx'
doc.save(path)
print(path)
