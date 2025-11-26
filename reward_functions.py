import re

global PRINTED_TIMES
PRINTED_TIMES = 0
global PRINT_EVERY_STEPS
PRINT_EVERY_STEPS = 5
    
def get_verifiable_reward_functions():
    reasoning_start = "<start_working_out>"
    reasoning_end   = "<end_working_out>"
    solution_start = "<SOLUTION>"
    solution_end = "</SOLUTION>"

    match_format = re.compile(
        rf"^[\s]{{0,}}"\
        rf"{reasoning_start}.+?{reasoning_end}.*?"\
        rf"{solution_start}(.+?){solution_end}"\
        rf"[\s]{{0,}}$",
        flags = re.MULTILINE | re.DOTALL
    )

    match_numbers = re.compile(
        solution_start + r".*?([\d\.\,]{1,})",
        flags = re.MULTILINE | re.DOTALL
    )
    
    def match_format_exactly(completions, **kwargs):
        scores = []
        for completion in completions:
            score = 0
            response = completion[0]["content"]
            # Match if format is seen exactly!
            if match_format.search(response) is not None: score += 3.0
            scores.append(score)
        return scores

    def match_format_approximately(completions, **kwargs):
        scores = []
        for completion in completions:
            score = 0
            response = completion[0]["content"]
            # Count how many keywords are seen - we penalize if too many!
            # If we see 1, then plus some points!
            score += 0.5 if response.count(reasoning_start) == 1 else -1.0
            score += 0.5 if response.count(reasoning_end)   == 1 else -1.0
            score += 0.5 if response.count(solution_start)  == 1 else -1.0
            score += 0.5 if response.count(solution_end)    == 1 else -1.0
            scores.append(score)
        return scores

    def check_answer(prompts, completions, answer, **kwargs):
        question = prompts[0][-1]["content"]
        responses = [completion[0]["content"] for completion in completions]
    
        extracted_responses = [
            guess.group(1)
            if (guess := match_format.search(r)) is not None else None \
            for r in responses
        ]
    
        scores = []
        for guess, true_answer in zip(extracted_responses, answer):
            score = 0
            if guess is None:
                scores.append(0)
                continue
            # Correct answer gets 3 points!
            if guess == true_answer:
                score += 3.0
            # Match if spaces are seen, but less reward
            elif guess.strip() == true_answer.strip():
                score += 1.5
            else:
                # We also reward it if the answer is close via ratios!
                # Ie if the answer is within some range, reward it!
                try:
                    ratio = float(guess) / float(true_answer)
                    if   ratio >= 0.9 and ratio <= 1.1: score += 1.0
                    elif ratio >= 0.8 and ratio <= 1.2: score += 0.5
                    else: score -= 1.5 # Penalize wrong answers
                except:
                    score -= 1.5 # Penalize
            scores.append(score)
        return scores

    def check_numbers(prompts, completions, answer, **kwargs):
        question = prompts[0][-1]["content"]
        responses = [completion[0]["content"] for completion in completions]
    
        extracted_responses = [
            guess.group(1)
            if (guess := match_numbers.search(r)) is not None else None \
            for r in responses
        ]
    
        scores = []
        # Print only every few steps
        global PRINTED_TIMES
        global PRINT_EVERY_STEPS
        if PRINTED_TIMES % PRINT_EVERY_STEPS == 0:
            print('*'*20, f"Question:\n{question}", f"\nAnswer:\n{answer[0]}", f"\nResponse:\n{responses[0]}", f"\nExtracted:\n{extracted_responses[0]}")
        PRINTED_TIMES += 1
    
        for guess, true_answer in zip(extracted_responses, answer):
            if guess is None:
                scores.append(0)
                continue
            # Convert to numbers
            try:
                true_answer = float(true_answer.strip())
                # Remove commas like in 123,456
                guess       = float(guess.strip().replace(",", ""))
                scores.append(1.5 if guess == true_answer else -0.5)
            except:
                scores.append(0)
                continue
        return scores

    return (
        match_format_exactly,
        match_format_approximately,
        check_answer,
        check_numbers,
    )


####

import re

global PRINTED_TIMES
PRINTED_TIMES = 0
global PRINT_EVERY_STEPS
PRINT_EVERY_STEPS = 5
    
def get_verifiable_reward_functions():
    answer_start = "<ANSWER>"
    answer_end = "</ANSWER>"

    # Match format: anything followed by <ANSWER>content</ANSWER>
    match_format = re.compile(
        rf"{answer_start}(.+?){answer_end}",
        flags=re.MULTILINE | re.DOTALL
    )

    match_numbers = re.compile(
        answer_start + r".*?([\d\.\,]{1,})",
        flags=re.MULTILINE | re.DOTALL
    )
    
    def match_format_exactly(completions, **kwargs):
        scores = []
        for completion in completions:
            score = 0
            response = completion[0]["content"]
            # Match if format is seen exactly - has <ANSWER> tags with content
            if match_format.search(response) is not None: score += 3.0
            scores.append(score)
        return scores

    def match_format_approximately(completions, **kwargs):
        scores = []
        for completion in completions:
            score = 0
            response = completion[0]["content"]
            # Count how many keywords are seen - we penalize if too many!
            # If we see exactly 1 of each, give points
            score += 0.5 if response.count(answer_start) == 1 else -1.0
            score += 0.5 if response.count(answer_end) == 1 else -1.0
            scores.append(score)
        return scores

    def check_answer(prompts, completions, answer, **kwargs):
        question = prompts[0][-1]["content"]
        responses = [completion[0]["content"] for completion in completions]
    
        # Extract from model completions (which should have <ANSWER> tags)
        extracted_responses = [
            guess.group(1).strip()
            if (guess := match_format.search(r)) is not None else None \
            for r in responses
        ]
    
        scores = []
        for guess, true_answer in zip(extracted_responses, answer):
            score = 0
            if guess is None:
                scores.append(0)
                continue
            
            # Clean the true_answer - extract from tags if present
            clean_answer = true_answer
            if answer_start in true_answer:
                answer_match = match_format.search(true_answer)
                if answer_match:
                    clean_answer = answer_match.group(1).strip()
            
            # Correct answer gets 3 points!
            if guess == clean_answer:
                score += 3.0
            # Match if spaces are seen, but less reward
            elif guess.strip() == clean_answer.strip():
                score += 1.5
            else:
                # We also reward it if the answer is close via ratios!
                try:
                    ratio = float(guess) / float(clean_answer)
                    if ratio >= 0.9 and ratio <= 1.1: score += 1.0
                    elif ratio >= 0.8 and ratio <= 1.2: score += 0.5
                    else: score -= 1.5  # Penalize wrong answers
                except:
                    score -= 1.5  # Penalize
            scores.append(score)
        return scores

    def check_numbers(prompts, completions, answer, **kwargs):
        question = prompts[0][-1]["content"]
        responses = [completion[0]["content"] for completion in completions]
    
        extracted_responses = [
            guess.group(1)
            if (guess := match_numbers.search(r)) is not None else None \
            for r in responses
        ]
    
        scores = []
        # Print only every few steps
        global PRINTED_TIMES
        global PRINT_EVERY_STEPS
        if PRINTED_TIMES % PRINT_EVERY_STEPS == 0:
            print('*'*20, f"Question:\n{question}", f"\nAnswer:\n{answer[0]}", f"\nResponse:\n{responses[0]}", f"\nExtracted:\n{extracted_responses[0]}")
        PRINTED_TIMES += 1
    
        for guess, true_answer in zip(extracted_responses, answer):
            if guess is None:
                scores.append(0)
                continue
            
            # Clean the true_answer - extract from tags if present
            clean_answer = true_answer
            if answer_start in true_answer:
                answer_match = match_format.search(true_answer)
                if answer_match:
                    clean_answer = answer_match.group(1).strip()
            
            # Convert to numbers
            try:
                clean_answer = float(clean_answer.strip())
                # Remove commas like in 123,456
                guess = float(guess.strip().replace(",", ""))
                scores.append(1.5 if guess == clean_answer else -0.5)
            except:
                scores.append(0)
                continue
        return scores

    return (
        match_format_exactly,
        match_format_approximately,
        check_answer,
        check_numbers,
    )
