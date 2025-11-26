from datasets import load_dataset

def load_chat_dataset(path="openai/gsm8k", name="main", split="train", include_cot=False):
    dataset = load_dataset(path, name, split=split)

    reasoning_start = "<start_working_out>"
    reasoning_end   = "<end_working_out>"
    solution_start = "<SOLUTION>"
    solution_end = "</SOLUTION>"
    
    def extract_hash_answer(text):
        if "####" not in text: return None
        return text.split("####")[1].strip()

    def modify_answer_split(text):
        if "####" not in text: return None
        cot, answer = text.split("####")
        return cot.strip() + solution_start + answer.strip() + solution_end
    
    system_prompt = \
    f"""You are given a problem.
    Think about the problem and provide your working out.
    Place it between {reasoning_start} and {reasoning_end}.
    Then, provide your solution between {solution_start}{solution_end}"""

    dataset = dataset.map(lambda x: {
        "prompt" : [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": x["question"]},
        ],
        "answer": modify_answer_split(x["answer"]) if include_cot else extract_hash_answer(x["answer"]),
    })
    print(dataset[0])
    return dataset

def get_max_prompt_length(dataset, tokenizer):
    max_prompt_length = max(dataset.map(
        lambda x: {
            "tokens" : tokenizer.apply_chat_template(
                x["prompt"],
                add_generation_prompt = True,
                tokenize = True
            )
        },
        batched = True,
    ).map(lambda x: {"length" : len(x["tokens"])})["length"])

    print("Max prompt length:", max_prompt_length)
    return max_prompt_length


def add_sft_column(ds, tokenizer):
    def build_sft_text(example):
        """
        Turn (prompt, answer) into a single chat-formatted string:
        [system, user] -> assistant(answer)
        """
        messages = example["prompt"] + [
            {"role": "assistant", "content": example["answer"]},
        ]
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,  # we're supervising the assistant turn
        )
        return {"text": text}
    
    cols_to_remove = [c for c in ds.column_names if c not in ("prompt", "answer")]
    return ds.map(build_sft_text, remove_columns=cols_to_remove)


####


from datasets import load_dataset

def load_chat_dataset(path="openai/gsm8k", name="main", split="train", include_cot=False):
    dataset = load_dataset(path, name, split=split)
    answer_start = "<ANSWER>"
    answer_end = "</ANSWER>"
    
    def extract_hash_answer(text):
        if "####" not in text: return None
        return text.split("####")[1].strip()
    
    def modify_answer_with_cot(text):
        if "####" not in text: return None
        cot, answer = text.split("####")
        return cot.strip() + "\n" + answer_start + answer.strip() + answer_end
    
    system_prompt = \
    f"""You are given a problem.
Think about the problem step-by-step and provide your working out.
Then, provide your final answer between {answer_start}{answer_end} tags."""
    
    dataset = dataset.map(lambda x: {
        "prompt": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": x["question"]},
        ],
        "answer": modify_answer_with_cot(x["answer"]) if include_cot else extract_hash_answer(x["answer"]),
    })
    print(dataset[0])
    return dataset

def get_max_prompt_length(dataset, tokenizer):
    max_prompt_length = max(dataset.map(
        lambda x: {
            "tokens": tokenizer.apply_chat_template(
                x["prompt"],
                add_generation_prompt=True,
                tokenize=True
            )
        },
        batched=True,
    ).map(lambda x: {"length": len(x["tokens"])})["length"])
    print("Max prompt length:", max_prompt_length)
    return max_prompt_length

def add_sft_column(ds, tokenizer):
    def build_sft_text(example):
        """
        Turn (prompt, answer) into a single chat-formatted string:
        [system, user] -> assistant(answer)
        """
        messages = example["prompt"] + [
            {"role": "assistant", "content": example["answer"]},
        ]
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,  # we're supervising the assistant turn
        )
        return {"text": text}
    
    cols_to_remove = [c for c in ds.column_names if c not in ("prompt", "answer")]
    return ds.map(build_sft_text, remove_columns=cols_to_remove)