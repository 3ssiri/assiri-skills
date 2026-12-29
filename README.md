# Assiri Skills | مهارات عسيري

Created by **Ali Assiri | علي عسيري** · [GitHub](https://github.com/3ssiri) · [X](https://x.com/3li3)

## العربية
مكتبة مهارات عملية لوكلاء الذكاء الاصطناعي، تساعدهم على تنظيم العمل والتحقق من النتائج، واختيار المراجع التصميمية، وإنتاج مواد بصرية تراعي العربية. لا تتطلب منصة وسيطة، ولا تمنح صلاحيات أو تشغيلًا دائمًا تلقائيًا.

| المهارة | وظيفتها |
| --- | --- |
| [GoalLoop — حلقة الهدف](skills/goal-loop/) | تحديد هدف قابل للتحقق، توزيع العمل، حفظ نقاط الاستئناف، ومراجعة النتائج قبل إعلان الإنجاز. |
| [UI Design Reference Router](skills/ui-design-reference-router/) | اختيار المراجع المناسبة لتصميم الواجهات وتجربة المستخدم قبل البناء. |
| [Visual Director](skills/visual-director/) | تحويل الفكرة إلى مواصفات بصرية منضبطة، مع مراعاة العربية والدقة والاتساق. |
| [Arabic Video Overlay](skills/arabic-video-overlay/) | إضافة عناوين وبطاقات عربية وعلامات تعريف إلى الفيديو عبر Playwright وFFmpeg. |

## English
A collection of portable, practical Agent Skills for evidence-based execution, interface research, visual direction, and Arabic video overlays. Each skill defines a bounded workflow, not an autonomous hosting platform. Compatible hosts still need the necessary tools and permissions.

- **GoalLoop:** turn a goal into verifiable milestones, resilient handoffs, and evidence-based completion checks.
- **UI Design Reference Router:** choose focused interaction and interface references before implementation.
- **Visual Director:** translate visual intent into reusable, model-neutral specifications and quality checks.
- **Arabic Video Overlay:** render RTL captions and branding overlays on video.

## Install

```bash
git clone https://github.com/3ssiri/assiri-skills.git
cd assiri-skills
python -m pip install -r requirements.txt
python scripts/install_skill.py goal-loop --target agents
```

Replace `goal-loop` with another name from [the catalog](CATALOG.md). See [installation](docs/installation.md) for host-specific targets and prerequisites. A skill installation does not guarantee activation or unattended execution in every host.

## Validate

```bash
python scripts/validate_skills.py
python scripts/generate_catalog.py --check
python -m unittest discover -s tests -v
```

## Attribution and license
Copyright 2026 Ali Assiri. Apache-2.0. Each skill includes its own LICENSE and NOTICE to preserve attribution when installed individually. Third-party tools and linked resources retain their respective licenses; the library does not include their assets or code. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
