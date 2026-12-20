# تقرير المرحلة الأولى: مراجعة البيانات وتنظيفها وEDA

> نطاق هذا التقرير هو **المرحلة الأولى فقط**. لا يوجد تقسيم تدريب/اختبار، ولا تعويض للقيم الناقصة، ولا ترميز/تحجيم للميزات، ولا تدريب أو تقييم نماذج، ولا تطبيق أو تقرير نهائي.

## 1) ما تم فحصه والقرار

- ملف المصدر: `data/CKD_NHANES_2021_2023.csv` — 11,933 صفًا × 29 عمودًا.
- بصمة SHA-256 للمصدر عند التشغيل: `2fd5fb14eb7da5fe0e6e307ca5a8ca71ea3a966188329593acb4d9e18c8c6fb9`؛ لم يُكتب عليه.
- ملف الكود الموجود كان يكرر الفحوص، يستخدم `plt.show()` في جزء من الرسوم، ويكتب فوق ملف cleaned السابق. استبدلنا هذا المسار بتشغيل واحد منظم؛ النسخة السابقة لم تُحذف.
- لا يوجد في المجلد قاموس بيانات أو ملف يشرح طريقة اشتقاق `ckd_stage` من القياسات. قاعدة target القديمة حُفظت كما هي لهذا التدقيق فقط؛ **`ckd_present` هدف وصفي مؤقت غير متحقق طبيًا، وليس هدفًا معتمدًا للتدريب**.
- لا تنتقل للمرحلة الثانية قبل أن يزوّد صاحب المشروع مصدرًا/كودًا يشرح اشتقاق `ckd_stage` ويعتمد تعريف target. لم نخترع عتبات أو طريقة طبية بديلة.
- ملف `nhanes_column_crosswalk.csv` يربط كل اسم محلي بمقابل NHANES مرشح ومصدره، ويميّز المطابقة المدعومة من المطابقة غير المؤكدة. أسماء الأعمدة الأصلية غير موجودة في CSV المحلي؛ لذلك لا ندّعي التحقق الصفّي حتى عندما تتطابق الأوصاف أو التوزيعات.

### Crosswalk الأعمدة ومصادر المطابقة

التفاصيل وحدود المطابقة ورابط الدليل الرسمي لكل عمود في [`nhanes_column_crosswalk.csv`](nhanes_column_crosswalk.csv). أهم أعمدة لم يثبت مصدرها/اشتقاقها: `bp_systolic`, `bp_diastolic`, `egfr`, `ckd_stage`, `ckd_present`. الحالة `candidate` تعني أن وصف NHANES يطابق المعنى، لكنها لا تثبت provenance صفّيًا.

| الاسم المقروء | متغير NHANES المرشح | حالة المطابقة | ملف NHANES |
|---|---|---|---|
| `participant_id` | `SEQN` | `candidate` | DEMO_L |
| `age` | `RIDAGEYR` | `candidate` | DEMO_L |
| `gender` | `RIAGENDR` | `supported_by_labels_and_counts` | DEMO_L |
| `ethnicity` | `RIDRETH3` | `supported_by_labels_and_counts` | DEMO_L |
| `education_level` | `DMDEDUC2` | `supported_by_labels_and_counts` | DEMO_L |
| `poverty_income_ratio` | `INDFMPIR` | `candidate` | DEMO_L |
| `bmi` | `BMXBMI` | `candidate` | BMX_L |
| `weight_kg` | `BMXWT` | `candidate` | BMX_L |
| `height_cm` | `BMXHT` | `candidate` | BMX_L |
| `bp_systolic` | `BPXOSY1 / BPXOSY2 / BPXOSY3 (possible source readings)` | `unconfirmed_aggregate` | BPXO_L |
| `bp_diastolic` | `BPXODI1 / BPXODI2 / BPXODI3 (possible source readings)` | `unconfirmed_aggregate` | BPXO_L |
| `serum_creatinine` | `LBXSCR` | `candidate` | BIOPRO_L |
| `blood_urea_nitrogen` | `LBXSBU` | `candidate` | BIOPRO_L |
| `albumin_serum` | `LBXSAL` | `candidate` | BIOPRO_L |
| `phosphorus` | `LBXSPH` | `candidate` | BIOPRO_L |
| `bicarbonate` | `LBXSC3SI` | `candidate` | BIOPRO_L |
| `calcium` | `LBXSCA` | `candidate` | BIOPRO_L |
| `uric_acid` | `LBXSUA` | `candidate` | BIOPRO_L |
| `urine_creatinine` | `URXUCR` | `candidate` | ALB_CR_L |
| `urine_albumin` | `URXUMA` | `candidate` | ALB_CR_L |
| `albumin_creatinine_ratio` | `URDACT` | `candidate` | ALB_CR_L |
| `diabetes_diagnosed` | `DIQ010` | `supported_by_labels_and_counts` | DIQ_L |
| `insulin_use` | `DIQ050` | `supported_by_labels_and_counts` | DIQ_L |
| `diabetes_pills` | `DIQ070` | `supported_by_labels_and_counts` | DIQ_L |
| `ever_smoked` | `SMQ020` | `supported_by_labels_and_counts` | SMQ_L |
| `current_smoker` | `SMQ040` | `supported_by_labels_and_counts` | SMQ_L |
| `egfr` | `No direct source variable established` | `unconfirmed_derived` | BIOPRO_L |
| `ckd_stage` | `No direct NHANES source variable established` | `unconfirmed_derived` | No verified source |
| `ckd_present` | `Project-derived from ckd_stage in existing code` | `provisional_project_target` | No verified source |

## 2) الحسابات قبل وبعد

| البند | العدد |
|---|---:|
| صفوف المصدر | 11,933 |
| أعمدة المصدر | 29 |
| صفوف `ckd_stage = Unknown` المستبعدة من تحليل الهدف | 5,607 (46.99% من المصدر) |
| صفوف المرحلة المعروفة بعد التنظيف | 6,326 |
| أعمدة ملف التنظيف (بما فيها target وقياسات التحليل) | 29 |
| تكرارات الصف الكامل التي أزيلت | 0 |
| participant_id مكرر بعد إزالة الصف الكامل المتطابق | 0 |
| Unknown وكان `ckd_present=1` في المصدر | 5,607 |
| تعارض target/المرحلة ضمن الصفوف المعروفة | 0 |

لأغراض التدقيق الوصفي فقط، أُعيد حساب target من المرحلة المعروفة وفق القاعدة الحالية: `No CKD → 0`، وأي فئة `Stage ... → 1`. لم تُعامل `Unknown` كمرض؛ أزيلت من هذا التحليل. **هذه القاعدة مؤقتة وغير متحققة طبيًا لأن طريقة اشتقاق `ckd_stage` غير موثقة؛ لا تعتمد target ولا تبدأ المرحلة الثانية قبل تأكيد المصدر.**

### توزيع target بعد الاستبعاد

| target | المعنى بحسب تسمية المرحلة | العدد | النسبة |
|---:|---|---:|---:|
| 0 | No CKD stage label (source label) | 3,592 | 56.78% |
| 1 | وجود تسمية CKD stage (مؤقتة) | 2,734 | 43.22% |

توزيع المراحل والهدف متاح أيضًا في `stage_counts.csv` و`target_counts.csv`.

### ما الذي نعرفه عن Unknown؟

لا يوجد حقل يشرح سبب `Unknown` لكل شخص. الجدول التالي يبيّن فقط عدد الخانات الفارغة في الأعمدة المختارة بين سجلات Unknown؛ لا يثبت أن سبب كل حالة هو نقص القياس.

| العمود | خانات فارغة / صفوف Unknown |
|---|---:|
| `age` | 0 / 5607 |
| `serum_creatinine` | 5607 / 5607 |
| `egfr` | 5607 / 5607 |
| `urine_albumin` | 3656 / 5607 |
| `urine_creatinine` | 3656 / 5607 |
| `albumin_creatinine_ratio` | 3656 / 5607 |

## 3) التكرار، الأكواد، وmissing

- التكرارات الكاملة: 0; تكرار `participant_id`: 0. لم يُحذف أي شخص بناء على تشابه جزئي.
- تم تحويل رفض (7) و«لا أعرف» (9) إلى missing في الأعمدة التي يجيز فيها دليل السؤال ذلك. لم تُحوّل إجابة diabetes `3 = Borderline` إلى missing، ولم تُحوّل أي قيمة أخرى.
- الأعداد المصدرية التي حُولت:

| العمود | رفض (7) | لا أعرف (9) | المجموع |
|---|---:|---:|---:|
| `diabetes_diagnosed` | 0 | 4 | 4 |
| `insulin_use` | 0 | 0 | 0 |
| `diabetes_pills` | 0 | 7 | 7 |
| `ever_smoked` | 7 | 7 | 14 |
| `current_smoker` | 0 | 0 | 0 |
| `education_level` | 0 | 11 | 11 |

التفسير التفصيلي لكل كود وعدده قبل/بعد استبعاد Unknown موجود في `response_code_interpretations.csv`. ملف CSV المنظف يحتفظ بالقيم الأصلية 1/2/3/4/5 كما هي، ويحتفظ بكل الأعمدة التحليلية؛ فقط 7 و9 أصبحت missing.

أعلى نسب missing بعد استبعاد Unknown:

| العمود | العدد | النسبة |
|---|---:|---:|
| `insulin_use` | 5560 | 87.89% |
| `diabetes_pills` | 4686 | 74.08% |
| `current_smoker` | 4089 | 64.64% |
| `education_level` | 885 | 13.99% |
| `poverty_income_ratio` | 793 | 12.54% |
| `ever_smoked` | 677 | 10.70% |
| `bp_diastolic` | 193 | 3.05% |
| `bp_systolic` | 193 | 3.05% |

إجمالي الخلايا الفارغة بالمصدر 114,393، وبعد الاستبعاد وتحويل أكواد الرفض/لا أعرف 17,686. `missing_values_before.csv` و`missing_values_after.csv` يحتويان كل الأعمدة. القيم الفارغة تظل missing؛ لم يُجرَ تعويض. تفصيل skip pattern موجود في `skip_pattern_audit.csv` و`skip_pattern_crosstabs.csv`:

- insulin_use: الدليل يقول إن سؤال الإنسولين موجه لمن أُبلغوا بتشخيص السكري؛ الخانات خارج المجموعة المؤهلة مفصولة تحليليًا عن missing بين المؤهلين.
- current_smoker وever_smoked: التصنيفات في التدقيق متنافية وشاملة. إذا كان شرط الفرع missing تُسجل «أهلية غير معروفة»، ولا تُحسب كأنها «لم يُسأل»؛ تُفصل عن عدم الانطباق وعن missing الحقيقي بعد ثبوت الأهلية.
- diabetes_diagnosed: العمر المفقود يجعل الأهلية غير معروفة؛ الاستجابة المفقودة مع عمر مؤهل تُعد missing، وليس skip مفترضًا.
- education_level: السؤال للبالغين 20 سنة فأكثر؛ القيم الفارغة دون 20 سنة هي غير منطبقة، وتُفصل عن missing لدى البالغين في التدقيق.
- diabetes_pills: المصدر لا يتضمن متغير prediabetes الذي يدخل في أهلية السؤال. لذلك تبقى أهلية بعض الصفوف غير معروفة، ولا نصفها «لم يُسأل»؛ ولا نُخمن أهلية كل شخص.
- `categorical_within_target_skip_aware.csv` يفصل «غير منطبق/لم يُسأل» عن missing الرد قدر ما تسمح به المتغيرات الموجودة؛ حالة حبوب السكري تظل «أهلية غير محسومة» عند غياب معلومة prediabetes.

## 4) EDA والرسوم

جميع الجداول العددية محفوظة CSV في `outputs/stage1_qa_followup/`. الرسوم محفوظة PNG في `outputs/stage1_qa_followup/charts/` ولا تستدعي نافذة عرض:

- `target_distribution.png` و`stage_distribution.png`: التوازن والفئات.
- `missingness_top15.png`: أكثر الأعمدة missing بعد التنظيف.
- توزيعات age وBMI وblood urea nitrogen وurine albumin.
- `urine_albumin_log1p.png`: عرض log1p لتسهيل قراءة الذيل الطويل فقط؛ لا يتغير ملف البيانات.
- رسوم علاقة القياسات الأربعة بالهدف عبر boxplots؛ أُخفيت نقاط outlier بصريًا في الرسم فقط، ولم تُحذف من البيانات.
- `correlation_heatmap.png`: ارتباط Pearson استكشافي بالأزواج المتاحة.

الجداول المتاحة: `dataset_overview.csv`، `descriptive_statistics.csv`، `numeric_by_target.csv` (count/mean/median/std/min/max)، `categorical_within_target.csv`، `categorical_within_target_skip_aware.csv`، `correlations_with_target.csv`، `skewness.csv`، `iqr_outliers.csv`، `numeric_range_checks.csv`، وملفات target/missing/stage/skip-pattern أعلاه.

### أرقام ملحوظة من EDA

| القياس | عدد القيم غير الفارغة (target 0 / 1) | المتوسط (0 / 1) | الوسيط (0 / 1) |
|---|---:|---:|---:|
| `age` | 3,592 / 2,734 | 38.92 / 61.38 | 37.00 / 65.00 |
| `bmi` | 3,546 / 2,699 | 28.58 / 29.73 | 27.10 / 28.60 |
| `blood_urea_nitrogen` | 3,590 / 2,733 | 12.77 / 17.15 | 12.00 / 16.00 |
| `urine_albumin` | 3,522 / 2,680 | 11.45 / 66.95 | 8.45 / 11.59 |

هذه مقارنة وصفية داخل السجلات المعروفة فقط. مثلًا، urine_albumin متوسطه يتأثر بذيل طويل؛ الوسيط أقل بكثير من المتوسط، لذلك ما نعتمدش على المتوسط وحده ولا نعتبر الفرق سببًا.

أعلى ارتباطات Pearson مع target:

| العمود | الارتباط | عدد القيم المتاحة |
|---|---:|---:|
| `egfr` | -0.687 | 6,326 |
| `age` | 0.537 | 6,326 |
| `blood_urea_nitrogen` | 0.377 | 6,323 |
| `serum_creatinine` | 0.343 | 6,326 |
| `bp_systolic` | 0.282 | 6,133 |

الارتباطات تشمل قياسات ممنوعة من التدريب وقد تكون مرتبطة ببناء target؛ معروضة للتحقق الوصفي فقط، وليست ادعاء أداء أو علاقة سببية.

أعلى قيم skew:

| العمود | skew |
|---|---:|
| `albumin_creatinine_ratio` | 32.18 |
| `urine_albumin` | 20.82 |
| `serum_creatinine` | 15.61 |
| `blood_urea_nitrogen` | 2.34 |

تقدير IQR للأطراف البعيدة (لا حذف):

| العمود | عدد / غير فارغ | النسبة |
|---|---:|---:|
| `albumin_creatinine_ratio` | 770 / 6,202 | 12.42% |
| `urine_albumin` | 762 / 6,202 | 12.29% |
| `albumin_serum` | 197 / 6,326 | 3.11% |
| `blood_urea_nitrogen` | 194 / 6,323 | 3.07% |

نسب فئات مختارة داخل كل مجموعة target:

| العمود | target | الفئة | العدد | نسبة المجموعة |
|---|---:|---|---:|---:|
| `diabetes_diagnosed` | 0 | Borderline | 99 | 2.76% |
| `diabetes_diagnosed` | 0 | Missing response among age-eligible | 1 | 0.03% |
| `diabetes_diagnosed` | 0 | No | 3,228 | 89.87% |
| `diabetes_diagnosed` | 0 | Yes | 264 | 7.35% |
| `diabetes_diagnosed` | 1 | Borderline | 104 | 3.80% |
| `diabetes_diagnosed` | 1 | No | 2,128 | 77.83% |
| `diabetes_diagnosed` | 1 | Yes | 502 | 18.36% |
| `ever_smoked` | 0 | Missing response among eligible adults | 8 | 0.22% |
| `ever_smoked` | 0 | No | 1,953 | 54.37% |
| `ever_smoked` | 0 | Not applicable (under age 18) | 581 | 16.17% |
| `ever_smoked` | 0 | Yes | 1,050 | 29.23% |
| `ever_smoked` | 1 | Missing response among eligible adults | 1 | 0.04% |
| `ever_smoked` | 1 | No | 1,459 | 53.37% |
| `ever_smoked` | 1 | Not applicable (under age 18) | 87 | 3.18% |
| `ever_smoked` | 1 | Yes | 1,187 | 43.42% |

## 5) منع التسرب وحدود التفسير

`CKD_Cleaned_Stage1.csv` يحتفظ عمدًا بـ`participant_id`, `ckd_stage`, `ckd_present`, `egfr`, `serum_creatinine`, `albumin_creatinine_ratio`, `urine_albumin`, و`urine_creatinine` لأغراض التدقيق والتحليل. هذه الأعمدة **ممنوعة من أي تدريب لاحق مبدئيًا**: الهدف/المرحلة أو معرّف شخص، أو قياسات تدخل مباشرة أو قد ترتبط مباشرة باشتقاق eGFR/ACR والمرحلة. لا توجد قائمة ميزات تدريب في هذا التنفيذ. يلزم تثبيت تعريف المرحلة مع المشرف قبل اعتماد قائمة نهائية للمرحلة الثانية.

- التحليل وصفي لا سببي؛ الارتباط لا يثبت أن عاملًا سبب CKD.
- صفوف Unknown كثيرة (5,607)، وقد يسبب الاستبعاد تحيزًا في العينة؛ لا تُعمم النسب كأنها انتشار سكاني.
- ملف المصدر لا يحتوي أوزان/تصميم العينة اللازمة لتقدير NHANES السكاني؛ النتائج غير موزونة.
- الداتا مقطعية، ولا توثق مدة استمرار الحالة؛ لا ندّعي تشخيصًا طبيًا أو chronicity.
- القيم المتطرفة حُصرت بقاعدة IQR ولم تُحذف. هذا فحص إحصائي لا حكم طبي على صلاحية القياس.
- فحص القيم السالبة: لم تُرصد قيم سالبة في المتغيرات المستمرة بعد التنظيف. راجع `numeric_range_checks.csv`؛ فحص عام فقط وليس تحققًا من الحدود الطبية.
- ملفات المصدر لا توضح وحدات القياس أو خوارزمية اشتقاق `ckd_stage`؛ لا نفسر الحدود طبيًا.

## 6) مرجع الأكواد والقرارات للمشرف

| السؤال | القرار الحالي | البديل المرفوض | سبب الاختيار | الخطر | سؤال المعيد/الإجابة بجملة |
|---|---|---|---|---|---|
| هل `Unknown` يساوي target=1؟ | استبعاده من التحليل الوصفي، مع إبقاء قاعدة target الحالية للصفوف المعروفة فقط. | اعتبار كل Unknown حالة موجبة. | لا توجد دلالة في المصدر تثبت إصابة هذه الصفوف. | الاستبعاد قد يسبب تحيزًا إذا كانت Unknown مرتبطة بخصائص العينة. | «هل نعتبر المجهول موجبًا؟» — لا نملك دليلًا، ونحتاج تفسير مصدر Unknown. |
| هل target معتمد؟ | لا؛ `ckd_present` مؤقت وصفي غير متحقق طبيًا. | اعتماد label كما هو أو استبداله بعتبات سريرية مفترضة. | لا يوجد مصدر يشرح اشتقاق `ckd_stage`. | قد تكون labels والارتباطات الناتجة خاطئة طبيًا. | «ما مصدر/كود اشتقاق المرحلة؟» — نحتاجه قبل اعتماد الهدف أو الانتقال للمرحلة الثانية. |
| ماذا تعني 7 و9؟ | تحويلها إلى missing في الأعمدة المدعومة بالـcodebook مع توثيق الأعداد. | إبقاؤها كقيم رقمية أو اعتبارها إجابة «لا». | دليل NHANES يعرّفها كرفض/لا أعرف لا كاستجابة موضوعية. | إذا كان ترميز عمود ما مختلفًا فسيتغير missing count؛ راجع crosswalk. | «نخلي 7 و9 أرقام؟» — لا، موثّق أنها رفض/لا أعرف في هذه الأسئلة. |
| كيف نصنف missing في فروع الأسئلة؟ | أهلية مجهولة عند فقد شرط الفرع؛ عدم الانطباق وmissing المؤكد فئتان مستقلتان. | تسمية كل missing في شرط فرع مفقود «لم يُسأل». | لا يمكن إثبات التخطي دون معرفة شرط الأهلية. | الخلط يقلل missing الحقيقي ويحرّف نسب الاستجابة. | «هل الخانة الفاضية معناها لم يُسأل؟» — فقط إذا أثبتت الإجابة السابقة ذلك. |
| كيف نتعامل مع `diabetes_pills`؟ | نُظهر الأهلية غير المحسومة عند غياب متغير prediabetes. | اعتبار كل إجابة فارغة عند diabetes=No غير منطبقة. | prediabetes شرط موثق لكنه غير موجود في CSV. | قد تُحسب حالات missing/skip خطأً. | «هل عندك متغير prediabetes؟» — غير موجود بالملف الحالي ونحتاجه لتحديد الأهلية. |
| هل النتائج تمثل السكان؟ | لا؛ تحليل وصفي غير موزون. | وصف نسب العينة بأنها انتشار وطني. | ملف المشروع لا يحتوي أوزان وتصميم العينة اللازمين. | تعميم غير صحيح على السكان. | «هل النسب انتشار سكاني؟» — لا، هي نسب العينة المتاحة فقط. |
| هل نبدأ المرحلة الثانية؟ | لا؛ نتوقف حتى تأكيد مصدر stage والهدف. | بدء preprocessing أو التدريب قبل التحقق. | تعريف target شرط سابق لأي إعداد نموذج. | تدريب نموذج على target غير موثوق. | «ننتقل للمرحلة الثانية؟» — بعد تزويد المصدر وموافقة صريحة فقط. |

### مراجع رسمية لمعاني الأكواد

- [NHANES DIQ_L (2021–2023): diabetes, insulin, oral medication](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm)
- [NHANES SMQ_L (2021–2023): cigarette questions and skip guidance](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.htm)
- [NHANES DEMO_L (2021–2023): adult education codes](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm)

## 7) حالة المرحلة

المرحلة الأولى شُغّلت وأُنتجت الملفات المدرجة في README. نتوقف هنا؛ لا يبدأ preprocessing أو تدريب/تقييم أو تطبيق أو تقرير نهائي حتى يقدّم المستخدم طريقة اشتقاق `ckd_stage` ويوافق صراحةً على تعريف target والمرحلة التالية.
