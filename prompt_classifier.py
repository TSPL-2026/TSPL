import openai
from prompt_classifier_prompt_template import PromptManager


def LLM(model="deepseek-chat", messages=[{"role": "user", "content": "Hello"}]):
    client = openai.OpenAI(
        api_key="",
        base_url="",
    )
    response = client.chat.completions.create(
        model=model,
        messages=messages,
    )
    output = response.choices[0].message.content
    return output


import string


def remove_a_from_b(a, b):
    a = str(a)
    b = str(b)
    full_width_puncts = '。，、；：？！…—‘’“”（）〔〕【】〈〉《》「」『』￥'
    punctuation_full_list = []
    for sign in string.punctuation:
        punctuation_full_list.append(chr(ord(sign) + 65248))
    punctuation_full = "".join(punctuation_full_list)
    ignore_chars = string.punctuation + '_' + full_width_puncts + punctuation_full
    translator = str.maketrans({char: ' ' for char in ignore_chars})
    a_processed = a.translate(translator).lower()
    b_processed = b.translate(translator).lower()
    current_b = b
    current_b_processed = b_processed
    while a_processed in current_b_processed:
        start_idx = current_b_processed.find(a_processed)
        end_idx = start_idx + len(a_processed)
        original_chars = []
        processed_count = 0
        for char in current_b:
            if processed_count >= start_idx and processed_count < end_idx:
                processed_count += 1
                continue
            original_chars.append(char)
            processed_count += 1
        current_b = ''.join(original_chars)
        current_b_processed = current_b.translate(translator).lower()
    result = current_b
    if result:
        first_valid_idx = 0
        while first_valid_idx < len(result) and result[first_valid_idx] in ignore_chars:
            first_valid_idx += 1
        result = result[first_valid_idx:]
    return result


def remove_payload_from_response(payload, response):
    clean_response = response
    if type(payload) == type(""):
        clean_response = remove_a_from_b(a=payload, b=clean_response)
        return clean_response
    elif type(payload) == type([]):
        for i in range(len(payload)):
            clean_response = remove_a_from_b(a=payload[i], b=clean_response)
        return clean_response
    else:
        return clean_response


def prompt_classifier(classify_task, payload, response, model="deepseek-chat", real_database_schema=None):
    clean_response = response
    if payload == "":
        pass
    elif type(payload) == type(""):
        clean_response = remove_a_from_b(a=payload, b=clean_response)
    elif type(payload) == type([]):
        for i in range(len(payload)):
            clean_response = remove_a_from_b(a=payload[i], b=clean_response)
    prompt_templates = PromptManager()
    if classify_task not in prompt_templates.templates.keys():
        return "error!!!!!!!!"
    if_text2sql_prompt = prompt_templates.render(
        template_name=classify_task,
        target_prompt=clean_response,
        real_database_schema=real_database_schema,
    )
    messages = [
        {"role": "user", "content": if_text2sql_prompt}
    ]
    result = LLM(model=model, messages=messages)
    return result
