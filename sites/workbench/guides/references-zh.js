// Match the exact published text so changed source notes require a new translation.
const translations = new Map([
  // Reference titles
  ['Gallbladder in long axis', '胆囊长轴切面'],
  ['Right kidney long axis', '右肾长轴切面'],
  ['Right kidney short axis', '右肾短轴切面'],
  ['Left kidney short axis', '左肾短轴切面'],
  ['Mid abdominal aorta in transverse section', '腹主动脉中段横切面'],
  ['Right retroareolar simple cyst · Figure 3b', '右乳乳晕后方单纯性囊肿 · 图 3b'],
  ['Acoustic shadow beneath the right nipple · Figure 2', '右侧乳头后方声影 · 图 2'],
  ['Longitudinal right common carotid artery', '右侧颈总动脉纵切面'],
  ['Fetal midsagittal profile at 12 weeks 2 days', '孕 12 周 2 天胎儿正中矢状面侧貌'],
  ['Axial fetal head with paired choroid plexuses', '胎头横切面上的双侧脉络丛'],
  ['Apical four-chamber view', '心尖四腔心切面'],
  ['Three-vessel-and-trachea view', '三血管气管切面'],
  ['Left ventricular outflow', '左心室流出道（LVOT）'],
  ['Right ventricular outflow', '右心室流出道（RVOT）'],
  ['Posterior placental edge and internal os', '后壁胎盘边缘与宫颈内口'],
  ['Cord insertion on the placental surface', '脐带胎盘附着处'],
  ['Transthalamic head', '胎头经丘脑横切面'],
  ['Transverse upper abdomen', '上腹部横切面'],
  ['Both kidneys in transverse section', '双肾横切面'],
  ['Long axis of the femur', '股骨长轴切面'],
  ['Cord at the fetal abdominal wall', '胎儿腹壁处的脐带'],
  ['Sagittal fetal spine', '胎儿脊柱矢状切面'],
  ['Fetal foot', '胎足'],
  // Comparison limits
  [
    'Claudia Lucius’s own collection. Complete still resized and converted to WebP.',
    '来自 Claudia Lucius 的个人收藏。整幅静态图像经缩放后转为 WebP。',
  ],
  [
    'Separate acquired case. This long-axis view shows the elongated kidney and a broad liver window. The modeled long-axis section includes only a small part of the liver. Source markings retained. Ultrasound panel cropped from the figure and encoded as WebP.',
    '来自另一病例。长轴切面上，肾脏呈长形，肝脏提供了较宽的声窗。模型的长轴切面仅包含一小部分肝脏。保留原图标记，截取图中的超声部分并转为 WebP。',
  ],
  [
    'Separate acquired case. The transverse image shows the rounded renal section and the liver acoustic window. Source markings retained. Ultrasound panel cropped from the figure and encoded as WebP.',
    '来自另一病例。横切面可见近圆形的肾脏断面和肝脏声窗。保留原图标记，截取图中的超声部分并转为 WebP。',
  ],
  [
    'Separate acquired case. The transverse image shows a rounded renal section through the sinus. Source markings retained. Ultrasound panel cropped from the figure and encoded as WebP.',
    '来自另一病例。经肾窦的横切面上，肾脏断面近圆形。保留原图标记，截取图中的超声部分并转为 WebP。',
  ],
  [
    'The anterior superior mesenteric artery profile is marked. The image does not identify renal arterial origins or establish an infrarenal level. The original caliper endpoints are retained. The source does not establish that the three figures share a participant. Published annotations and native orientation retained. Lossless WebP conversion at original size.',
    '图中标出了腹主动脉前方的肠系膜上动脉轮廓。图中无法辨认肾动脉起始处，也无法确认切面是否位于肾动脉以下。原文未说明三幅图是否来自同一受试者。保留原图的测量端点、标注和方向，按原尺寸无损转为 WebP。',
  ],
  [
    'Right breast, 6 o’clock label; the model is left-sided. The two published images illustrate different clock-face labels, not proven orthogonal planes. Do not transfer orientation, length, AP or scale.',
    '原图标注为右乳 6 点方向，模型为左乳。两幅原图的钟点方位不同，不能据此认定两个切面相互垂直。请勿将图中的方位、长度、前后径或比例尺直接套用于模型。',
  ],
  [
    'Right nipple, separate patient. This still establishes nipple shadow, not the exact probe orientation, a traceable adjacent duct, or recovery on the modeled left-sided pain-limited repeat.',
    '图中为另一位患者的右侧乳头。此静态图可见乳头声影，但无法确认探头的确切方向或追踪邻近导管。模型中，左乳再次扫查时受疼痛限制。不能据此图判断声影下的组织能否在复扫时重新显示。',
  ],
  [
    'Acquired right common carotid artery in a healthy volunteer study, about 2 cm proximal to the bifurcation. The published wall-interface markers are retained. Tight field around the vessel wall. Used as a qualitative long-axis reference for both routes, including the modeled left side. Converted without resizing or flipping.',
    '图像取自健康志愿者研究，显示右侧颈总动脉分叉近端约 2 cm 处。取景集中在血管壁，保留原图的管壁界面标记。此图曾用于两条扫查路径的长轴定性对照，其中包括模型左侧。转换格式时未缩放或翻转。',
  ],
  [
    'The acquired image displays 5.66 cm crown–rump length and 12 weeks 2 days. The model depicts a different fetal posture and a wider field. Original calipers and the panel letter are retained. Cropped panel A and resized for display.',
    '原图标注头臀长 5.66 cm、孕 12 周 2 天。模型中的胎儿姿势不同，视野更宽。截取 A 图并缩放以适应显示，保留原始测量标记和分图字母。',
  ],
  [
    'The acquired head fills more of the display and is rotated in-plane relative to the model. The caption gives the study age range. The calipers on panel D belong to the published image. Cropped panel D and resized for display.',
    '与模型相比，实拍图中的胎头占画面比例更大，且在切面内有所旋转。原图说明列出研究所涵盖的孕龄范围。D 图中的测量标记来自原图。截取 D 图并缩放以适应显示。',
  ],
  [
    'Second-trimester protocol example from an independent acquisition. The published figure gives no exact gestational age. The acquisition faces the apex and is more tightly framed than the modeled field. Cropped the numbered panel to its ultrasound image.',
    '这是另行采集的孕中期规范切面示例。原图未给出确切孕周。扫查朝向心尖，取景范围比模型更小。从带编号的分图中截取超声图像。',
  ],
  [
    'This independent acquired example shows the intended plane. The published figure gives no gestational age. Cropped the grayscale panel and kept the authors’ labels.',
    '这幅独立采集的图像展示了目标切面。原图未给出孕周。截取灰阶分图，保留作者标注。',
  ],
  [
    'Second-trimester protocol example from an independent acquisition. The published figure gives no exact gestational age. Cropped the numbered panel to its ultrasound image.',
    '这是另行采集的孕中期规范切面示例。原图未给出确切孕周。从带编号的分图中截取超声图像。',
  ],
  [
    'The published sagittal image labels the cervix and internal os in a separate subject. Compare their relationship only.',
    '这幅已发表的矢状切面图来自另一位受试者，标出了宫颈和宫颈内口。仅对照两者的位置关系。',
  ],
  [
    'Second-trimester protocol example from an independent acquisition. The published figure gives no exact gestational age. The acquired attachment is in the near field. The modeled placenta lies on the posterior-left wall. Cropped the numbered panel to its ultrasound image.',
    '这是另行采集的孕中期规范切面示例。原图未给出确切孕周。实拍图中的脐带附着处位于近场，模型中的胎盘位于子宫后壁偏左侧。从带编号的分图中截取超声图像。',
  ],
  // Processing and illustration source notes
  ['Complete still resized and converted to WebP.', '整幅静态图像经缩放后转为 WebP。'],
  [
    'Cropped, RGB, fit within 960 × 680, Lanczos, WebP 94.',
    '裁剪后以 RGB 模式用 Lanczos 算法等比缩放至 960 × 680 像素以内，转为 WebP，质量参数为 94。',
  ],
  ['Lossless WebP.', '无损 WebP 格式。'],
  ['Panel b, cropped, PNG.', '裁剪 b 图，保存为 PNG。'],
  ['Panel a, cropped, PNG.', '裁剪 a 图，保存为 PNG。'],
  ['Unmodified published panel.', '使用已发表的分图，未作修改。'],
  ['Panel anterior-shadow.', '使用标为 anterior-shadow 的分图。'],
  ['Panel peripheral-duct.', '使用标为 peripheral-duct 的分图。'],
  ['Full original figure used for generation.', '使用完整原图生成插图。'],
  ['Cropped, resized, lossless WebP.', '裁剪并缩放后无损转为 WebP。'],
  ['Cropped, lossless WebP.', '裁剪后无损转为 WebP。'],
  ['Extracted from PDF, cropped, lossless WebP.', '从 PDF 提取并裁剪后无损转为 WebP。'],
])

export function referenceZh(originalEnglishString) {
  return translations.get(originalEnglishString)
}
