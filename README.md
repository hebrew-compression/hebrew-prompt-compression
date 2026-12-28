<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo_banner.png" />
    <img src="assets/logo_banner_light.png" alt="Hebrew Prompt Compression" width="440" />
  </picture>

  <p>
    <strong>Cut LLM token costs for Hebrew chatbots with a small local model that deletes low-value words and prefixes, without losing the facts that matter.</strong>
  </p>

 <p>
  <img src="https://img.shields.io/badge/status-in%20development-orange" alt="Status: In development" />
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/language-Hebrew-0038b8" alt="Language: Hebrew" />
  <img src="https://img.shields.io/badge/research-Prompt%20Compression-6C5CE7" alt="Research: Prompt Compression" />
  <img src="https://img.shields.io/badge/model-DictaBERT-2E8B57" alt="Model: DictaBERT" />
  <img src="https://img.shields.io/badge/ecosystem-Hugging%20Face-FFD21E?logo=huggingface&logoColor=black" alt="Ecosystem: Hugging Face" />
</p>

  <p>
    <sub>
      <strong>Developed by:</strong> Priel Krishtal & Liad Albocher
      <br>
      <strong>Academic Advisor:</strong> Dr. Yair Even-Zohar
    </sub>
  </p>

</div>

## Experiments & Modules
- **[Project Documents](./docs/)** - Reports and supporting project documents.

- **[Feasibility Test](./feasibility_test/)** - Experiments and benchmarks evaluating our hypothesis and POC

- **[Segmentation Check](./segmentation_check/)** - Testing and selecting the best text segmentation model (DictaBERT-joint vs DictaBERT-joint tiny) by segmentation accuracy and latency

- **[Teacher Selection](./teacher_selection/)** - Selecting and evaluating the teacher model that will label the training data (distillation). Results in [results and conclusions](./teacher_selection/results_and_conclusions.md).
  
## Why

Hebrew costs about **1.5× more tokens than English** on current LLM tokenizers. Customer-service chatbots resend the conversation history and retrieved documents on every call, so Hebrew-speaking businesses pay that premium again and again. Existing compressors are trained on English. In our tests the standard tool, LLMLingua-2, loses accuracy in Hebrew, mostly on negations and conditions.

![Hebrew/English token ratio by tokenizer](feasibility_test/results/01_tokenizer_ratios.png)

## What we're building

A compressor that runs locally between a chatbot backend and the LLM API, and shortens each request before it is sent:

<p align="center">
  <img src="assets/flow_diagram.png" alt="Flow: customer message, chatbot builds the request, Hebrew compressor trims it, LLM answers" width="860" />
</p>

- **Deletion only:** the compressor never rewrites, so it cannot invent facts.
- **Morpheme-level:** Hebrew prefixes (ו ה ש ב ל כ מ) are separate units, which word-level tools can't handle.
- **Distilled:** a strong LLM "teacher" compresses many examples; a small student model learns to copy its decisions and runs in milliseconds, with no LLM call.
- **Local and private:** the compressor runs on your own servers, so no data leaves your infrastructure before the request goes to your LLM provider.

## Results so far

We compared the teacher model with other ways to shorten the same 48 Hebrew customer-service cases (144 questions):

<p align="center">
  <img src="assets/teacher_results_he.png" alt="Tokens saved vs questions answered correctly in Hebrew: full text 95.8% correct; our teacher saves 54.6% at 93.6%; Sol 43.3% at 94.4%; Opus 44.6% at 95.1%; LLMLingua-2 50.8% at 86.1%; translate and LLMLingua-2 62.9% at 69.4%" width="760" />
</p>

- **Against LLMLingua-2:** our teacher saves slightly more tokens (54.6% vs 50.8%) and the chatbot answers more questions correctly (93.6% vs 86.1%).
- **Against GPT-6.1 Sol and Claude Opus 5.5:** accuracy is about the same, with about 10 points more tokens saved.

This is the teacher, not the final product. The small model that will learn from it is the next step. We also used these 48 cases to choose the teacher's settings, so the result still has to be confirmed on new cases. Differences of 2 to 4 points are within noise.

## License

TBD.