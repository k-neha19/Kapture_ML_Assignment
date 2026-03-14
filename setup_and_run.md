# Setup and Execution Guide

## Project Overview

This project demonstrates parameter-efficient fine-tuning of an instruction language model using the LoRA (Low Rank Adaptation) technique.
The goal is to generate domain-specific customer–agent EMI conversation responses.

---

## Environment Requirements

The project was implemented using the following environment:

* Python 3.10
* PyTorch
* HuggingFace Transformers
* PEFT (LoRA)
* BitsAndBytes (for 4-bit quantization)
* Datasets Library
* Google Colab (T4 GPU) or Local GPU system

---

## Folder Structure

```
project/
│
├── part_a/
│
├── part_b/
│     ├── finetune.ipynb
│     ├── lora_adapter/
│     ├── training_output.png
│     ├── model_response.png
│     ├── eval_outputs.png
│     ├── finetune_writeup.md
│
├── setup_and_run.md
```

---

## Steps to Run in Google Colab

### Step 1 – Open Notebook

Upload or open the `finetune.ipynb` file in Google Colab.

### Step 2 – Enable GPU

Go to **Runtime → Change Runtime Type → Select T4 GPU → Save**

### Step 3 – Install Required Libraries

Run the installation cell:

```
pip install transformers datasets peft accelerate bitsandbytes
```

### Step 4 – Execute the Pipeline

Run all notebook cells sequentially.

The notebook performs the following operations:

1. Loads the pretrained instruction model in 4-bit mode
2. Applies LoRA configuration to attention layers
3. Loads and tokenizes the EMI conversation dataset
4. Fine-tunes the model for one epoch
5. Generates sample agent responses
6. Runs evaluation tests
7. Saves the trained LoRA adapter

### Step 5 – Outputs Generated

* Training logs showing loss values
* Model generated conversational responses
* Evaluation test outputs
* Saved `lora_adapter/` folder

---

## Steps to Run in VS Code (Local Execution)

### Step 1 – Install Python

Install Python version 3.10 or above.

### Step 2 – Create Virtual Environment

Windows:

```
python -m venv venv
venv\Scripts\activate
```

Linux / Mac:

```
python3 -m venv venv
source venv/bin/activate
```

### Step 3 – Install Dependencies

```
pip install torch transformers datasets peft accelerate bitsandbytes jupyter
```

### Step 4 – Launch Notebook

```
jupyter notebook
```

Open `finetune.ipynb` and run all cells.

---

## Hardware Recommendation

* GPU with minimum 12GB–16GB VRAM is recommended
* If GPU is unavailable, batch size and quantization settings must be adjusted

---

## Expected Outcome

After successful execution:

* The model adapts to EMI conversation style
* Training loss is displayed
* Domain-specific agent responses are generated
* Evaluation outputs confirm task learning
* LoRA adapter is saved for future reuse

---
