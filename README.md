# مشروع CKD — التنظيف، النمذجة، والتطبيق

## حدود الشغل

المشروع يراجع البيانات وينظفها ويعمل EDA، وينفذ تصنيفًا ثنائيًا، ويقدم تطبيق Streamlit عامًا وCKD Demo، مع تقرير نهائي وعرض تقديمي. ملف الداتا الأصلي ومخرجات المرحلة الأولى متسابين كما هم؛ نتائج المرحلة الثانية في `outputs/stage2/`.

## التشغيل

من داخل المجلد ده:

```powershell
python -m pip install -r requirements.txt
python main.py
python stage2_modeling.py
streamlit run streamlit_app.py
```

`main.py` يعيد تشغيل المرحلة الأولى، و`stage2_modeling.py` يشغّل المرحلة الثانية بعد توفر مخرجات المرحلة الأولى. المسارات محسوبة نسبيًا لمكان كل سكربت، فمش مهم تشغّله منين. الرسومات تُحفظ بدون فتح نوافذ.

لتشغيل الاختبارات المركزة:

```powershell
python -m unittest discover -s tests -v
```

## Phase 3: Streamlit application and final report

Start the web application with:

```powershell
streamlit run streamlit_app.py
```

The app uses dark mode and separates general analysis from the CKD example. Loading the CKD example fixes the target to `ckd_present` and fixes the 13 approved model features; leakage columns are never selectable. Uploaded generic datasets get a suggested binary target and sensible default features. Machine Learning compares Dummy, Logistic Regression, KNN, Decision Tree, Random Forest, Gradient Boosting, and Soft Voting, selecting by cross-validation F1 on training data rather than test-set F1. Visualization uses robust dark-theme Plotly charts for Histogram, Bar, Box, Scatter, Line, Count, and Correlation.

The external usability test dataset is `test_datasets/adult.csv`, documented in `test_datasets/adult_dataset_documentation.md`. It is not used to train or tune the CKD model.

The final editable report is `report/Final_Report.md`, and the generated PDF is `report/Final_Report.pdf`.

## الملفات المهمة

- المصدر كما هو: `data/CKD_NHANES_2021_2023.csv`
- النسخة الجديدة بعد التنظيف: `outputs/stage1_qa_followup/CKD_Cleaned_Stage1.csv` — فيها كل أعمدة التحليل، بما فيها `participant_id` والمرحلة والقياسات الممنوعة من التدريب.
- تقرير المرحلة الأولى: `outputs/stage1_qa_followup/phase1_report.md`
- ملخص التشغيل: `outputs/stage1_qa_followup/run_summary.json`
- جداول الفحص وEDA: ملفات CSV بجانب التقرير، ومنها missing قبل/بعد، target/stages، الإحصاء الوصفي، معدلات الفئات داخل كل target، نسخة معدلات تفصل skip عن missing، الارتباط، skew، IQR، فحص النطاقات السالبة، وskip patterns.
- Crosswalk الأعمدة المحلية لمتغيرات NHANES المرشحة ومصادرها: `outputs/stage1_qa_followup/nhanes_column_crosswalk.csv`. حالة كل ربط مذكورة بوضوح؛ أسماء المصدر الأصلية غير موجودة في CSV المحلي، فلا يُدّعى إثبات صفّي حيث لا يتوفر.
- الرسومات: `outputs/stage1_qa_followup/charts/`
- المرحلة الثانية (نموذج ونتائج وتقرير): `outputs/stage2/`؛ التفاصيل في التقرير أدناه.
- ملف `outputs/CKD_Cleaned_Dataset.csv` والرسومات القديمة لم يتم استبدالهم؛ تعامل معاهم كمخرجات قديمة لأنهم من تشغيل الكود السابق.

## قرارات وحدود لازم تبقى واضحة

1. صف `ckd_stage = Unknown` مايتحسبش حالة موجبة. بنستبعده من التحليل، وبنعيد target من المرحلة المعروفة؛ السبب الفردي لـUnknown مش موجود كعمود في المصدر.
2. معاني 7 و9 اتراجعت على أدلة NHANES الرسمية وروابطها موجودة في التقرير. 7 = رفض، و9 = لا أعرف، وبيتحولوا لـmissing مع توثيق العدد. إجابة borderline تفضل فئة مستقلة.
3. الخانة الفاضية مش معناها «لا». في أسئلة أدوية السكري والتدخين فيه skip patterns؛ اللي نقدر نثبته اتفصل عن missing، واللي ماينفعش نعرفه من الملف اتساب غير محسوم.
4. `diabetes_pills` أهلية سؤاله بتتأثر كمان بإجابة prediabetes، والعمود ده مش موجود في الملف. عشان كده مافرضناش على كل missing إنها «لا ينطبق».
5. مفيش قاموس في المشروع يشرح إزاي اتولدت `ckd_stage`. بموافقة صريحة، تعريف المرحلة الثانية هو: بعد استبعاد Unknown، `No CKD -> 0` وكل Stage 1 حتى Stage 5 -> 1. ده **تعريف تصنيف داخل الداتاسيت فقط**؛ لا يثبت اشتقاق المرحلة ولا صحة طبية. الموديل يتنبأ بوسم الداتاسيت، وليس تشخيصًا طبيًا.
6. تدقيق skip patterns بيقسم الصفوف لفئات متنافية وشاملة. لو شرط الفرع نفسه missing، النتيجة «الأهلية غير معروفة» مش «لم يُسأل». أهلية `diabetes_pills` تظل غير محسومة لبعض الصفوف لغياب معلومة prediabetes.
7. التحليل غير موزون، وماينفعش يتقدم كتقدير انتشار للسكان. الارتباط مش سببية، وIQR مش سبب لحذف القيم.
8. `participant_id`, `ckd_stage`, `ckd_present`, `egfr`, `serum_creatinine`, `albumin_creatinine_ratio`, `urine_albumin`, و`urine_creatinine` ممنوعة من ميزات التدريب. لا يعاد اشتقاق الهدف من eGFR أو ACR. التقرير يشرح بقية القرارات وحدود توقيت القياسات.

## كلمات ببساطة

- **EDA:** استكشاف البيانات بالجداول والرسوم قبل بناء أي موديل.
- **Missing:** قيمة مش موجودة؛ ماتتعوضش تلقائيًا.
- **Skip pattern:** السؤال مايتسألش أصلًا بسبب إجابة سابقة؛ ده غير إن الشخص رفض أو ماعرفش.
- **IQR/outlier:** قاعدة إحصائية بتحدد قيم بعيدة عن أغلب القيم؛ هنا بنعدّها بس ومابنحذفهاش.
- **Skew:** ميل التوزيع ناحية ذيل طويل.
- **Correlation:** قياس ارتباط وصفي بين عمودين، مش دليل إن واحد سبب التاني.
- **Data leakage:** دخول target أو معلومة اتبنى منها target كأنها توقع مستقل.

## حدود المرحلة الثانية

المرحلة الثانية مشروطة بالتعريف الداخلي أعلاه فقط؛ مصدر اشتقاق `ckd_stage` ما زال غير متوفر، وبالتالي لا يجوز وصف النتائج بأنها تشخيص أو تحقق سريري. أهلية `diabetes_pills` تظل غير محسومة لبعض الصفوف لغياب معلومة prediabetes، والمفقود لا يتحول إلى «لا». نفّذ `python stage2_modeling.py` لإعادة إنتاج النتائج، وراجع `outputs/stage2/phase2_report.md` لنتائج الاختبار، اختيار النموذج، BUN ablation، والقيود.
