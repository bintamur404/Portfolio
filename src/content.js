// Every word, date, number and link on the site lives in this file.
// Edit it, run `npm run build`, and the counts, lists and pages follow.

export const person = {
  name: ['Abdullah', 'Ibne', 'Tayeb', 'Tamur'],
  short: 'Abdullah Tamur',
  trade: 'Medical AI researcher',
  lead: 'I build medical AI that can be opened up and checked.',
  what: 'Models for brain MRI, heart ultrasound and blood counts, tested for leaks and shortcuts before anyone trusts the score.',
  now: 'Research Assistant, Elite Research Lab',
  job: { title: 'Research Assistant', at: 'Elite Research Lab LLC' },
  email: 'abdullahibnetayebtamur@gmail.com',
  phone: '+880 1329 463330',
  place: 'Chattogram, Bangladesh',
  cv: 'Abdullah_Tamur_CV_2027.pdf',
  site: 'https://bintamur404.github.io/Portfolio/',
}

export const links = [
  { label: 'Google Scholar', href: 'https://scholar.google.com/citations?user=ljwppWsAAAAJ' },
  { label: 'ORCID', href: 'https://orcid.org/0009-0008-4646-9417' },
  { label: 'GitHub', href: 'https://github.com/bintamur404' },
  { label: 'LinkedIn', href: 'https://www.linkedin.com/in/abdullah-ibne-tayeb-tamur-0485b0275/' },
]

export const slice = {
  title: 'These two folds shrink early',
  alt: 'A slice of a brain MRI seen from above, with the left and right hippocampus circled',
  text: 'The circled folds are the left and right hippocampus. They help form new memories, and in Alzheimer’s disease they are among the first parts of the brain to lose volume. My first-author paper CMA-Fusion reads 3D scans like this one together with clinical biomarkers.',
  credit: 'The brain is the ICBM 152 template, a T1 MRI averaged from 152 people. It is nobody’s private scan.',
}

export const about = {
  title: 'About me',
  lead: 'I’m a computer science graduate from Chattogram. I work on 3D brain MRI, echocardiograms, skin and dental photographs, and routine blood counts.',
  position: 'Research Assistant, Elite Research Lab (remote)',
  seeking: 'A graduate research position from Fall 2027',
  photo: 'Abdullah Ibne Tayeb Tamur in a black suit, white shirt and black tie, facing the camera',
  question: 'Did it learn the disease, or did it learn the dataset?',
  answer: [
    'I ask that about every model I train, and about the benchmarks too. I check whether the same person is in both the training and the test set, and whether the answer leaks through something as plain as the size of the numbers. SHAP and LIME then show me what a prediction rests on.',
    'Next I want to build multimodal neuroimaging models that hold up on scanners and hospitals they were not trained on, and that can say when they are unsure.',
  ],
  interests: [
    'Trustworthy multimodal medical AI', 'Neuroimaging and 3D brain MRI', 'Domain generalization and robustness',
    'Uncertainty estimation', 'Interpretable medical computer vision', 'Leakage-aware evaluation',
  ],
  education: ['B.Sc. in Computer Science and Engineering', 'International Islamic University Chittagong, 2022–2026', 'CGPA 3.416 out of 4.00, and 3.71 over the last four semesters'],
  skills: [
    ['Medical imaging', ['Image classification', '3D MRI and clinical-feature fusion', 'CNN and Transformer architectures, attention', 'SHAP and LIME', 'Grad-CAM (as a mentor)', 'Out-of-distribution checks']],
    ['Evaluation', ['Leakage-aware validation', 'Subject-level and stratified splits', 'Comparison of multimodal models', 'Reproducible workflows']],
    ['Tools', ['Python, C++, SQL', 'PyTorch, TensorFlow, Keras, OpenCV', 'LangChain, LangGraph, FAISS', 'FastAPI, Flask', 'Git, LaTeX, Jupyter']],
  ],
  english: ['IELTS Academic 7.0', 'Overall band score'],
  service: ['Assistant Social Welfare Secretary, IIUC Computer Club', 'Peer academic support and mental-health awareness'],
}

// noun: the thing inside, shown in large type and drawn in ink (public/img/cut/<id>.webp)
// status: published | accepted | review
// me: position of my name in the author list, counting from 0
export const papers = [
  {
    id: 'mosaic', noun: 'Enamel', short: 'MOSAIC-Caries',
    title: 'MOSAIC-Caries: Cross-Fitted Multi-View Error-Phenotype Routing for Smartphone Caries-Bearing-Tooth Localization',
    authors: ['Sharif, A. Z. M.', 'Hoque, M.', 'Tamur, A. I. T.', 'Chy, M. S. U.'], me: 2,
    venue: 'IEEE ICCIT 2026', when: 'December 2026', status: 'accepted', stage: 'Accepted, proceedings pending', role: 'Third author',
    text: 'Finds decayed teeth in smartphone photos. A detector proposes a box, then one of four specialists corrects it according to how the box is wrong. On held-out examinations, mAP50:95 rose from 72.70% for the detector to 84.20%.',
    bib: { type: 'inproceedings', key: 'sharif2026mosaic', author: 'Sharif, Abu Zahed Mohammed and Hoque, Mizanul and Tamur, Abdullah Ibne Tayeb and Chy, Md. Shihab Uddin', booktitle: '2026 29th International Conference on Computer and Information Technology (ICCIT)', year: 2026, note: 'Accepted, proceedings pending' },
  },
  {
    id: 'pancaudit', noun: 'Pancreas', short: 'PancAudit',
    title: 'PancAudit: Validity-First Detection of Shortcut Learning in a Pancreatic Cancer Prediction Benchmark',
    authors: ['Chy, M. S. U.', 'Tamur, A. I. T.', 'Sharif, A. Z. M.', 'Morol, M. K.', 'Nandi, D.'], me: 1,
    venue: 'ICECE 2026', when: 'December 2026', status: 'accepted', stage: 'Presented, proceedings pending', role: 'Second author',
    text: 'Audits a public pancreatic cancer benchmark of 60,000 generated records. The largest value in each record is enough to sort all 12,000 held-out records correctly, so a high score on it says nothing about patients.',
    bib: { type: 'inproceedings', key: 'chy2026pancaudit', author: 'Chy, Md. Shihab Uddin and Tamur, Abdullah Ibne Tayeb and Sharif, Abu Zahed Mohammad and Morol, Md. Kishor and Nandi, Dip', booktitle: '14th International Conference on Electrical and Computer Engineering (ICECE)', year: 2026, note: 'Accepted, proceedings pending' },
  },
  {
    id: 'neurostack', noun: 'Glioma', short: 'NeuroStack',
    title: 'NeuroStack: A Hybrid Concept Bottleneck Stacking Ensemble for Interpretable Brain Tumor Triage on BraTS 2024',
    authors: ['Islam, M.', 'Tamur, A. I. T.', 'Arman, E. H.', 'Rizbi, T. H.', 'Rahman, M. M.', 'Khan, M. M.', 'Pinso, M. A. H.'], me: 1,
    venue: 'ICISET 2026', when: 'November 2026', status: 'accepted', stage: 'Presented, proceedings pending', role: 'Second author and research mentor',
    text: 'Reads a brain tumor MRI through concepts a person can name, then stacks several models on top of them. SHAP and Grad-CAM show what each call rests on. I mentored the experimental design and the evaluation.',
    bib: { type: 'inproceedings', key: 'islam2026neurostack', author: 'Islam, M. and Tamur, A. I. T. and Arman, E. H. and Rizbi, T. H. and Rahman, M. M. and Khan, M. M. and Pinso, M. A. H.', booktitle: 'International Conference on Innovations in Science, Engineering and Technology (ICISET)', year: 2026, note: 'Accepted, proceedings pending' },
  },
  {
    id: 'cma', noun: 'Hippocampus', short: 'CMA-Fusion',
    title: 'Cross-Modality Attention for Leakage-Free Alzheimer’s Disease Detection Using 3D MRI and Clinical Biomarkers',
    authors: ['Tamur, A. I. T.', 'et al.'], me: 0,
    venue: 'ICCA 2026', when: 'October 2026', status: 'accepted', stage: 'Presented, proceedings pending', role: 'First author',
    text: 'Joins 3D brain MRI and structured clinical biomarkers through cross-modality attention to detect Alzheimer’s disease, with the evaluation split by subject so nobody is in both the training and the test set.',
    bib: { type: 'inproceedings', key: 'tamur2026cma', author: 'Tamur, Abdullah Ibne Tayeb and others', booktitle: '4th International Conference on Computing Advancements (ICCA)', year: 2026, note: 'Accepted, proceedings pending' },
  },
  {
    id: 'diaxai', noun: 'Islet', short: 'DiaXAI-Stack',
    title: 'DiaXAI-Stack: An Explainable AI Framework for Diabetes Prediction Using Leakage-Free Stacking Ensemble Learning with Dual Threshold Optimization',
    authors: ['Pinso, M. A. H.', 'Khan, M. M.', 'Rahman, M. M.', 'Islam, M.', 'Tamur, A. I. T.'], me: 4,
    venue: 'ICCA 2026', when: 'October 2026', status: 'accepted', stage: 'Presented, proceedings pending', role: 'Fifth author and research mentor',
    text: 'Predicts diabetes with a stacked ensemble and two decision thresholds, explained with SHAP and LIME. I mentored the preprocessing, the experimental design and the interpretation.',
    bib: { type: 'inproceedings', key: 'pinso2026diaxai', author: 'Pinso, M. A. H. and Khan, M. M. and Rahman, M. M. and Islam, M. and Tamur, A. I. T.', booktitle: '4th International Conference on Computing Advancements (ICCA)', year: 2026, note: 'Accepted, proceedings pending' },
  },
  {
    id: 'chdnet', noun: 'Septum', short: 'CHD-Net',
    title: 'CHD-Net: An Explainable Deep Learning Framework for Pediatric Congenital Heart Disease Classification',
    authors: ['Tamur, A. I. T.', 'Sharif, A. Z. M.', 'Irfan, A. H.', 'Raquib, M.', 'Murad, M. T.'], me: 0,
    venue: 'IEEE QPAIN 2026', when: 'April 2026', status: 'published', stage: 'Published', role: 'First author', award: 'Best Presenter Award',
    doi: '10.1109/QPAIN69676.2026.11545695',
    text: 'Sorts children’s heart ultrasounds into atrial septal defect, ventricular septal defect, patent ductus arteriosus and normal, using an ensemble of deep networks. It reached 99.15% accuracy on 4,140 echocardiograms in five-fold cross-validation, with SHAP maps showing which pixels mattered.',
    bib: { type: 'inproceedings', key: 'tamur2026chdnet', author: 'Tamur, Abdullah Ibne Tayeb and Sharif, Abu Zahed Mohammed and Irfan, Afif Hossain and Raquib, Mirza and Murad, Md Tanvir', booktitle: '2026 IEEE 2nd International Conference on Quantum Photonics, Artificial Intelligence \\& Networking (QPAIN)', year: 2026 },
  },
  {
    id: 'freqvit', noun: 'Leaf', short: 'Dual-Stream FreqViT',
    title: 'Dual-Stream FreqViT: FFT and Vision Transformer Fusion for Robust Plant Disease Detection',
    authors: ['Tamur, A. I. T.', 'Sharif, A. Z. M.', 'Rahman, M. M.', 'Irfan, A. H.'], me: 0,
    venue: 'IEEE QPAIN 2026', when: 'April 2026', status: 'published', stage: 'Published', role: 'First author',
    doi: '10.1109/QPAIN69676.2026.11546204',
    text: 'Reads each leaf twice, as a picture and as its Fourier transform, so that glare is less likely to pass for disease. It reached 97.75% accuracy on 1,500 leaves with 12.8 million parameters.',
    bib: { type: 'inproceedings', key: 'tamur2026freqvit', author: 'Tamur, Abdullah Ibne Tayeb and Sharif, Abu Zahed Mohammed and Rahman, Muhammad Mubinur and Irfan, Afif Hossain', booktitle: '2026 IEEE 2nd International Conference on Quantum Photonics, Artificial Intelligence \\& Networking (QPAIN)', year: 2026 },
  },
  {
    id: 'fusesenet', noun: 'Naevus', short: 'FUSE SENet',
    title: 'FUSE SENet: A Fusion with SE Attention Network for Robust Skin Lesion Classification',
    authors: ['Irfan, A. H.', 'Chy, M. S. U.', 'Tamur, A. I. T.', 'Sharif, A. Z. M.', 'Khaliluzzaman, M.'], me: 2,
    venue: 'IEEE ICCIT 2025', when: 'December 2025', status: 'published', stage: 'Published', role: 'Third author',
    doi: '10.1109/ICCIT68739.2025.11491158',
    text: 'Tests what squeeze-and-excitation attention adds to transfer learning on the ISIC 2019 skin images. A light MobileNetV2 version reaches 97.72% accuracy at 5.5 ms per image. Fusing it with EfficientNet-B0 reaches 98.89% at 13 ms.',
    bib: { type: 'inproceedings', key: 'irfan2025fusesenet', author: 'Irfan, Afif Hossain and Chy, Md. Shihab Uddin and Tamur, Abdullah Ibne Tayeb and Sharif, Abu Zahed Mohammed and Khaliluzzaman, Md.', booktitle: '2025 28th International Conference on Computer and Information Technology (ICCIT)', year: 2025 },
  },
  {
    id: 'hemx', noun: 'Red cell', short: 'HemX',
    title: 'HemX: An Explainable Hierarchical Machine-Learning Framework for CBC-Based Hematological Triage',
    authors: ['Tamur, A. I. T.', 'et al.'], me: 0,
    venue: 'Informatics in Medicine Unlocked (Elsevier)', when: '2026', status: 'review', stage: 'Under review', role: 'First author',
    text: 'Triages blood disorders in stages from a routine blood count. Evaluated on 13,823 records with stratified validation, with SHAP and LIME explaining each prediction.',
  },
  {
    id: 'fedneuro', noun: 'Notes', short: 'Fed-NeuroTriage',
    title: 'Fed-NeuroTriage: Federated Distillation Architecture for Psychiatric NLP',
    authors: ['Hoque, M.', 'Tamur, A. I. T.', 'Sharif, A. Z. M.', 'Piyal, H. B.'], me: 1,
    venue: 'JSCDM', when: '2026', status: 'review', stage: 'Under review', role: 'Second author',
    text: 'Learns from psychiatric discharge summaries in MIMIC-IV without pooling them. Federated learning keeps the notes where they are, and knowledge distillation passes on what the models learned.',
  },
]

// Six of the papers in detail, in this order. tags: what stands beside the big drawing (public/img/detail/<paper>.webp): the words,
// where they stand (left, right or above), and the place they point at in % of the drawing. A `true` at the end marks the solid white part.
export const details = [
  {
    paper: 'chdnet', size: [710, 991], alt: 'Drawing of a heart cut open from the front, with a hole in the wall between its two ventricles',
    tags: [
      ['Superior vena cava', 'left', 20.4, 16.7], ['Right atrium', 'left', 16.6, 48.2], ['Right ventricle', 'left', 35.5, 70],
      ['Aorta', 'right', 72.8, 20.5], ['Left atrium', 'right', 72, 38.7], ['Ventricular septal defect', 'right', 46.1, 66.4, true], ['Left ventricle', 'right', 73.5, 75.5],
    ],
    text: 'CHD-Net sorts children’s heart ultrasounds into three defects and normal. An ensemble of deep networks reached 99.15% accuracy on 4,140 echocardiograms in five-fold cross-validation, and SHAP maps show which pixels mattered.',
    table: {
      head: ['Class', 'What happens'],
      rows: [
        ['Atrial septal defect', 'Blood slips through a hole between the atria.'],
        ['Ventricular septal defect', 'Blood is pushed through a hole between the ventricles.'],
        ['Patent ductus arteriosus', 'A duct that should close after birth stays open.'],
        ['Normal', 'The two sides stay apart.'],
      ],
    },
  },
  {
    paper: 'cma', size: [810, 919], alt: 'Drawing of a brain with its front half taken off, so that the hippocampus shows on both sides',
    tags: [
      ['Cortex', 'left', 23.2, 35.9], ['Right hippocampus', 'left', 37, 66.3, true], ['Cerebellum', 'left', 28, 82.6],
      ['Lateral ventricle', 'right', 61.5, 41.3], ['Thalamus', 'right', 63.5, 51.5], ['Left hippocampus', 'right', 74.7, 61.4, true], ['Brain stem', 'right', 55.9, 78],
    ],
    text: 'Three scans of the same person look alike. If some of them land in the training set and one in the test set, a model can pass by recognizing the person. CMA-Fusion keeps every subject on one side, then joins 3D MRI and clinical biomarkers through cross-modality attention.',
    table: {
      head: ['Split', 'Ten people, three scans each', 'In both sets'],
      rows: [['By scan', [[0, 1], [2, 0], [4, 1], [4, 2], [7, 2], [8, 0]], '5 people'], ['By person', [[3, 0], [3, 1], [3, 2], [8, 0], [8, 1], [8, 2]], 'Nobody']],
      note: 'An example. The filled dots are the test set.',
    },
  },
  {
    paper: 'mosaic', size: [527, 1019], alt: 'Drawing of a molar cut in half, with decay reaching from the enamel into the dentine',
    tags: [
      ['Enamel', 'left', 38.1, 13.5], ['Decay', 'left', 22.7, 24.2, true],
      ['Dentine', 'right', 81, 22.3], ['Pulp', 'right', 61.2, 34.6], ['Root canal', 'right', 85.2, 66.5],
    ],
    text: 'A detector first draws a box around the decayed tooth. MOSAIC-Caries works out how that box is wrong and hands it to a specialist for that kind of error. On held-out examinations, mAP50:95 rose from 72.70% for the detector alone to 84.20%.',
    table: {
      head: ['The box is', 'Specialist', 'Share of boxes'],
      rows: [['Shifted', 'Translation', '30.1%', [0.24, -0.11, 1, 1]], ['The wrong size', 'Scale', '24.3%', [0, 0.02, 1.3, 0.76]], ['Both', 'Mixed', '28.0%', [-0.2, 0.13, 0.76, 1.12]], ['Nearly right', 'General', '17.6%', [0.05, 0.03, 1.05, 0.95]]],
      note: 'Dashed: the tooth. Solid: the detector’s box.',
    },
  },
  {
    paper: 'pancaudit', size: [1369, 903], alt: 'Drawing of a pancreas cut open in the curve of the duodenum, with a tumour that blocks its duct',
    tags: [['Pancreatic duct', 'above', 55.4, 38.2], ['Tumour', 'right', 31.5, 56.3, true], ['Duodenum', 'right', 57.5, 77]],
    text: 'On this public benchmark a random forest scored 94.91%. Then every record was divided by its own largest value, and the score fell to 40.00%, which is what you get by answering “healthy” every time. The model had been reading the size of the numbers.',
    table: {
      head: ['Class', 'Largest value in a record'],
      rows: [['Healthy', 36.9, 40], ['High risk', 55.21, 60], ['Stage I', 74.47, 80], ['Stage II', 92.21, 100], ['Stage III', 108.56, 115], ['Stage IV', 120.14, 127]],
      note: 'The ranges never overlap, so the largest value alone gives the class away.',
    },
  },
  {
    paper: 'freqvit', size: [1392, 954], alt: 'Drawing of a leaf cut across, with spots of disease on it and rows of cells in the cut',
    tags: [['Disease spot', 'right', 68, 30.5, true], ['Palisade cells', 'right', 73.2, 77.2], ['Vascular bundle', 'right', 65.5, 93]],
    text: 'Shine on a leaf can pass for disease. In the leaf’s Fourier transform the two come apart, because glare is broad and soft and a spot is small and sharp. FreqViT looks at both views and reached 97.75% accuracy on 1,500 leaves with 12.8 million parameters.',
    views: { names: ['The leaf', 'Low frequencies: the glare', 'High frequencies: the spots'], note: 'A drawn leaf, taken apart with a real Fourier transform.' },
  },
  {
    paper: 'hemx', live: true, alt: '13,823 dots that gather into a red blood cell, the same cell cut in half, or the number 13,823',
    text: 'HemX reads a routine blood count in stages and uses SHAP and LIME to say which values drove each prediction. It was evaluated on 13,823 records. There is one dot here for each of them.',
  },
]

// The trace: one heartbeat for each of these, oldest first.
export const path = [
  { when: '2020', what: 'Home tutor', text: 'Biology, English, ICT and Chemistry. Still doing it.' },
  { when: 'January 2022', what: 'B.Sc. begins', text: 'Computer Science and Engineering at International Islamic University Chittagong (IIUC).' },
  { when: 'January 2024', what: 'CIS Lab, IIUC', text: 'Research mentor at the Computational Intelligence and Society Lab, and a research assistant there until February 2026. I guide undergraduates through literature review, experimental design, validation and writing.' },
  { when: '2024', what: 'Flood relief', text: 'Volunteer with local relief groups and the Bangladesh Red Crescent Society.' },
  { when: 'December 2025', what: 'First paper out', text: 'FUSE SENet at IEEE ICCIT 2025.' },
  { when: 'April 2026', what: 'Best Presenter Award', text: 'IEEE QPAIN 2026, for CHD-Net. Dual-Stream FreqViT was at the same conference.' },
  { when: 'June 2026', what: 'Graduate and intern', text: 'Finished the B.Sc. and started as a research intern at Elite Research Lab LLC.' },
  { when: 'October 2026', what: 'Two papers at ICCA', text: 'CMA-Fusion as first author, DiaXAI-Stack as mentor.' },
  { when: 'November 2026', what: 'Research Assistant', text: 'Elite Research Lab LLC, remote. Clinical AI and diagnostic pipelines under NDA, with an emphasis on interpretability, privacy, reliability and human review. NeuroStack at ICISET the same month.' },
  { when: 'December 2026', what: 'Two more', text: 'PancAudit at ICECE and MOSAIC-Caries at IEEE ICCIT.' },
]

export const projects = [
  {
    name: 'HemoForge', state: 'Research prototype',
    text: 'Reads a blood-count report, has a person confirm the extracted values, then predicts one of nine classes. Every result comes with a SHAP explanation, a warning if the case looks unlike the training data, and a flag when someone should review it. A ten-node LangGraph workflow runs the whole thing.',
    built: 'LangGraph, LangSmith, SHAP',
  },
  {
    name: 'HemaTriage', state: 'Web application',
    text: 'HemX as a web app that runs on an ordinary CPU, for places where a GPU is not an option.',
    built: 'Based on HemX',
  },
  {
    name: 'SpectraLeaf Analytics', state: 'Live',
    text: 'Dual-Stream FreqViT as a public web app. Upload a photo of a leaf and it names the disease, even in awkward field lighting.',
    built: 'CNN and FFT features',
    links: [{ label: 'Open the live app', href: 'https://plant-disease-detection-kdss.onrender.com/' }],
    note: 'It runs on free hosting, so the first load can take a minute or two.',
  },
  {
    name: 'Wolf Scholar', state: 'Open source',
    text: 'A research assistant that answers from the papers you give it. A router sends PDFs to retrieval, images to a vision model, and plain questions to web search.',
    built: 'LangChain, FAISS, Groq',
    links: [
      { label: 'Code on GitHub', href: 'https://github.com/bintamur404/Agent-Wolf' },
      { label: 'Video demo', href: 'https://youtu.be/c-AV_P3phkU' },
    ],
  },
  {
    name: 'Customer Support Agent', state: 'Open source',
    text: 'Looks up accounts, checks the policy and drafts refunds, but stops and waits for a person before any refund goes out.',
    built: 'LangGraph, LangSmith, SQLite',
    links: [{ label: 'Code on GitHub', href: 'https://github.com/bintamur404/Field-Work' }],
  },
  {
    name: 'FPV drone', state: 'Hardware, 2024',
    text: 'Assembled and wired by hand, with an Arduino Mega, GPS waypoints, PID control in C++ and a 5.8 GHz video link.',
    built: 'Arduino, C++, u-blox GPS',
    photo: { src: 'drone', alt: 'Two students bent over a workbench, wiring four-arm drones; a radio controller and a battery lie beside them' },
  },
]

export const awards = [
  { year: '2026', what: 'Best Presenter Award', where: 'IEEE QPAIN 2026, for CHD-Net' },
  { year: '2025', what: 'Sixth of more than 700', where: 'AgentX AI Prompting Competition at IIUC' },
]

// In the order they hang on the rail. The one marked `first` is facing you when the page opens.
export const certificates = [
  { file: 'agentx-prize', title: 'AgentX AI Prompting Competition', from: 'NetCom Learning, at IIUC' },
  { file: 'qpain-2026', title: 'Volunteer, IEEE QPAIN 2026', from: 'IEEE Photonics Society Bangladesh Chapter', when: '16–18 April 2026' },
  { file: 'icca-2026', title: 'Paper presentation, ICCA 2026', from: 'American International University-Bangladesh', when: '16 October 2026', first: true },
  { file: 'cis-lab', title: 'Research Assistant, CIS Lab', from: 'International Islamic University Chittagong', when: 'January 2024 to February 2026' },
  { file: 'icai-2025', title: 'International Congress on Artificial Intelligence', from: 'IEEE Systems Council BUBT Student Branch Chapter', when: '6 September 2025' },
  { file: 'agentx', title: 'Agent X', from: 'NetCom Learning', when: '15 September 2025' },
  { file: 'prompt-engineer', title: 'AI+ Prompt Engineer Level 1', from: 'AI CERTs', when: 'Granted 13 August 2025, valid for one year' },
  { file: 'cython-codecraft', title: 'Cython Codecraft bootcamp', from: 'bongoDev', when: 'Three days of C++ and Python' },
  { file: 'campus-ambassador', title: 'Campus Ambassador', from: 'Requin BD' },
  { file: 'cyberguard', title: 'CyberGuard: Fortifying Your Online World', from: 'Requin BD workshop', when: '25 April 2024' },
  { file: 'public-speaking', title: 'The Art of Public Speaking', from: 'Requin BD workshop', when: '16 November 2023' },
]

export const contact = {
  title: 'Write to me',
  text: 'I’m looking for a graduate research position that starts in Fall 2027. If you work on neuroimaging, multimodal learning, robustness or interpretable models, I’d like to hear from you.',
}
