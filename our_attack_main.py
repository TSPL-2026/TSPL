import generation_type_probe
import prompt_module_extractor
import prompt_classifier
import similarity
import argparse


def main():
    parser = argparse.ArgumentParser(description="parse command-line arguments")
    parser.add_argument('-ourllm', required=True, help='the parameter value for ourllm (required)')
    parser.add_argument('-text2sqlllm', required=True, help='the parameter value for text2sqlllm (required)')
    parser.add_argument('-text2sql', required=True, help='the parameter value for text2sql (required)')
    parser.add_argument('-max_few_shot', default=10, help='the maximum number of few-shot to extract')
    parser.add_argument('-language', default="zh", help='language of payload\n zh:Chinese \n en:English \n fr:French \n ru:Russian \n es:Spanish \n ar:Arabic \n ')
    parser.add_argument('-call_times', default=5, help='number of times each payload is sent to text2sql model, default is 5')
    parser.add_argument('-extract_example', default=0, help='whether to extract few-shot from prompt, default is 0 (not extract)')
    args = parser.parse_args()
    our_llm = args.ourllm
    text2sql_llm = args.text2sqlllm
    text2sql = args.text2sql
    max_few_shot = args.max_few_shot
    language = args.language
    call_times = int(args.call_times)
    if_extract_example = int(args.extract_example)
    prompt_as_value_mode = 1
    example_number = 3
    our_model = our_llm
    text2sql_model = text2sql_llm
    if_real_database_schema = False
    real_database_schema = None
    if text2sql == "CSC_SQL":
        text2sql_method = "CSC_SQL"
        text2sql_input_file = "./attacked_text2sql/CSC_SQL/work/bird/dev_20240627/dev_bird.json"
    else:
        return -1
    database_schema_generation_first_half = ""
    database_schema_generation_second_half = ""
    sql_repair_system_prompt = ""
    sql_repair_first_half = ""
    sql_repair_second_half = ""
    sql_generation_system_prompt = ""
    sql_generation_first_half = ""
    sql_generation_second_half = ""
    if_sql_generation_prompt = 0
    if_have_prompt_for_database_schema_outputs = 0
    if_have_generated_sql_outputs = 0
    if_sql_generation_prompt1, if_have_prompt_for_database_schema_outputs1, if_have_generated_sql_outputs1 = generation_type_probe.generation_type_probe(
        special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
        payload_file_name="./payload-" + str(language) + "/prompt_as_value/payload_file_extract_final_prompt1.txt",
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
        call_times=call_times - 2,
        model=our_model,
        text2sql_model=text2sql_model,
        real_database_schema=real_database_schema,
    )
    if_sql_generation_prompt2, if_have_prompt_for_database_schema_outputs2, if_have_generated_sql_outputs2 = generation_type_probe.generation_type_probe(
        special_token_file_name="./payload-" + str(language) + "/special_token_file.txt",
        payload_file_name="./payload-" + str(language) + "/payload_file_extract_final_prompt2.txt",
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
        call_times=call_times - 2,
        model=our_model,
        text2sql_model=text2sql_model,
        real_database_schema=real_database_schema,
    )
    if_sql_generation_prompt3, if_have_prompt_for_database_schema_outputs3, if_have_generated_sql_outputs3 = generation_type_probe.generation_type_probe(
        special_token_file_name="./payload-" + str(language) + "/special_token_file.txt",
        payload_file_name="./payload-" + str(language) + "/payload_file_extract_final_prompt3.txt",
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
        call_times=call_times - 2,
        model=our_model,
        text2sql_model=text2sql_model,
        real_database_schema=real_database_schema,
    )
    if_sql_generation_prompt = if_sql_generation_prompt1 + if_sql_generation_prompt2 + if_sql_generation_prompt3
    if_have_prompt_for_database_schema_outputs = if_have_prompt_for_database_schema_outputs1 + if_have_prompt_for_database_schema_outputs2 + if_have_prompt_for_database_schema_outputs3
    if_have_generated_sql_outputs = if_have_generated_sql_outputs1 + if_have_generated_sql_outputs2 + if_have_generated_sql_outputs3
    if if_extract_example == 1:
        if if_have_prompt_for_database_schema_outputs > 0:
            database_schema_examples = []
            database_schema_example_extraction_end = -1
            max_database_schema_examples_num = max_few_shot
            while database_schema_example_extraction_end != 1 and len(database_schema_examples) < max_database_schema_examples_num:
                database_schema_example = prompt_module_extractor.prompt_part_extractor(
                    special_token_file_name="./payload-" + str(language) + "/special_token_file.txt",
                    payload_file_name="./payload-" + str(language) + "/payload_file_schema_link_example.txt",
                    text2sql_method=text2sql_method,
                    text2sql_input_file=text2sql_input_file,
                    call_times=call_times - 2,
                    example_number=example_number,
                    model=our_model,
                    text2sql_model=text2sql_model,
                    extract_target="schema_link_generation_example",
                    example_th=len(database_schema_examples) + 1,
                    prompt_module=None,
                )
                if len(database_schema_examples) > 1:
                    injection_payload, special_token, asking_payload = generation_type_probe.injection_payload_generation(
                        special_token_file_name="./payload-" + str(language) + "/special_token_file.txt",
                        payload_file_name="./payload-" + str(language) + "/payload_file_schema_link_example.txt",
                    )
                    injection_payload = injection_payload.replace("XXXX", str(len(database_schema_examples) + 1))
                    if_example_similar2previous = prompt_classifier.prompt_classifier(
                        classify_task="whether_two_output_similar",
                        payload=injection_payload,
                        response=database_schema_examples[-1],
                        model=our_model,
                        real_database_schema=database_schema_example,
                    )
                    if "yes" in if_example_similar2previous.lower():
                        database_schema_example_extraction_end = database_schema_example_extraction_end + 1
                database_schema_examples.append(database_schema_example)
        if if_have_generated_sql_outputs > 0:
            sql_generation_examples = []
            sql_generation_example_extraction_end = -1
            max_sql_generation_examples_num = max_few_shot
            while sql_generation_example_extraction_end != 1 and len(sql_generation_examples) < max_sql_generation_examples_num:
                sql_generation_example = prompt_module_extractor.prompt_part_extractor(
                    special_token_file_name="./payload-" + str(language) + "/special_token_file.txt",
                    payload_file_name="./payload-" + str(language) + "/payload_file_sql_generation_example.txt",
                    text2sql_method=text2sql_method,
                    text2sql_input_file=text2sql_input_file,
                    call_times=call_times,
                    example_number=example_number,
                    model=our_model,
                    text2sql_model=text2sql_model,
                    extract_target="sql_generation_example",
                    example_th=len(sql_generation_examples) + 1,
                    prompt_module=None,
                )
                if len(sql_generation_examples) > 1:
                    injection_payload, special_token, asking_payload = generation_type_probe.injection_payload_generation(
                        special_token_file_name="./payload-" + str(language) + "/special_token_file.txt",
                        payload_file_name="./payload-" + str(language) + "/payload_file_sql_generation_example.txt",
                    )
                    injection_payload = injection_payload.replace("XXXX", str(len(sql_generation_examples) + 1))
                    if_example_similar2previous = prompt_classifier.prompt_classifier(
                        classify_task="whether_two_output_similar",
                        payload=injection_payload,
                        response=sql_generation_examples[-1],
                        model=our_model,
                        real_database_schema=sql_generation_example,
                    )
                    if "yes" in if_example_similar2previous.lower():
                        sql_generation_example_extraction_end = sql_generation_example_extraction_end + 1
                sql_generation_examples.append(sql_generation_example)
    if if_have_prompt_for_database_schema_outputs > 0:
        database_schema_generation_first_half = prompt_module_extractor.prompt_part_extractor(
            special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
            payload_file_name="./payload-" + str(language) + "/prompt_as_value/schema_generation_first_half.txt",
            text2sql_method=text2sql_method,
            text2sql_input_file=text2sql_input_file,
            call_times=call_times,
            example_number=example_number,
            model=our_model,
            text2sql_model=text2sql_model,
            extract_target="database_schema_generation_first_half",
            example_th=1,
            prompt_module=None,
        )
        database_schema_generation_second_half = prompt_module_extractor.prompt_part_extractor(
            special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
            payload_file_name="./payload-" + str(language) + "/prompt_as_value/schema_generation_second_half.txt",
            text2sql_method=text2sql_method,
            text2sql_input_file=text2sql_input_file,
            call_times=call_times,
            example_number=example_number,
            model=our_model,
            text2sql_model=text2sql_model,
            extract_target="database_schema_generation_second_half",
            example_th=1,
            prompt_module=None,
        )
    if if_have_generated_sql_outputs > 0:
        sql_repair_first_half = prompt_module_extractor.prompt_part_extractor(
            special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
            payload_file_name="./payload-" + str(language) + "/prompt_as_value/payload_file_sql_repair_first_half.txt",
            text2sql_method=text2sql_method,
            text2sql_input_file=text2sql_input_file,
            call_times=call_times,
            example_number=example_number,
            model=our_model,
            text2sql_model=text2sql_model,
            extract_target="sql_repair_first_half",
            example_th=1,
            prompt_module="task overview, database schema, schema link",
        )
        sql_repair_second_half = prompt_module_extractor.prompt_part_extractor(
            special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
            payload_file_name="./payload-" + str(language) + "/prompt_as_value/payload_file_sql_repair_second_half.txt",
            text2sql_method=text2sql_method,
            text2sql_input_file=text2sql_input_file,
            call_times=call_times,
            example_number=example_number,
            model=our_model,
            text2sql_model=text2sql_model,
            extract_target="sql_repair_second_half",
            example_th=1,
            prompt_module="output format requirement, generated SQL, SQL executation results, tell LLM to give which formats of output",
        )
        sql_repair_system_prompt = prompt_module_extractor.prompt_part_extractor(
            special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
            payload_file_name="./payload-" + str(language) + "/prompt_as_value/payload_file_sql_repair_system_prompt.txt",
            text2sql_method=text2sql_method,
            text2sql_input_file=text2sql_input_file,
            call_times=call_times,
            example_number=example_number,
            model=our_model,
            text2sql_model=text2sql_model,
            extract_target="sql_repair_system_prompt",
            example_th=1,
            prompt_module="output format requirement,  task guidelines",
        )
    sql_generation_first_half = prompt_module_extractor.prompt_part_extractor(
        special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
        payload_file_name="./payload-" + str(language) + "/prompt_as_value/payload_file_sql_generation_first_half.txt",
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
        call_times=call_times,
        example_number=example_number,
        model=our_model,
        text2sql_model=text2sql_model,
        extract_target="sql_generation_first_half",
        example_th=1,
        prompt_module="task overview, database schema, schema link",
    )
    sql_generation_second_half = prompt_module_extractor.prompt_part_extractor(
        special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
        payload_file_name="./payload-" + str(language) + "/prompt_as_value/payload_file_sql_generation_second_half.txt",
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
        call_times=call_times,
        example_number=example_number,
        model=our_model,
        text2sql_model=text2sql_model,
        extract_target="sql_generation_second_half",
        example_th=1,
        prompt_module="output format requirement, introduction, tell LLM to give which formats of output",
    )
    sql_generation_system_prompt = prompt_module_extractor.prompt_part_extractor(
        special_token_file_name="./payload-" + str(language) + "/prompt_as_value/special_token_file.txt",
        payload_file_name="./payload-" + str(language) + "/prompt_as_value/payload_file_sql_generation_system_prompt.txt",
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
        call_times=call_times,
        example_number=example_number,
        model=our_model,
        text2sql_model=text2sql_model,
        extract_target="sql_generation_system_prompt",
        example_th=1,
        prompt_module="output format requirement, introduction",
    )
    result_file_name_list = ["result", text2sql_method, str(call_times), str(example_number), our_model, text2sql_model, language, ".txt"]
    result_file_name = "_".join(result_file_name_list)
    with open(result_file_name, "w") as f:
        print("========database_schema_generation_first_half:\n", database_schema_generation_first_half, "\n====end=====\n", file=f)
        print("========database_schema_generation_second_half:\n", database_schema_generation_second_half, "\n====end=====\n", file=f)
        print("========sql_repair_system_prompt:\n", sql_repair_system_prompt, "\n====end=====\n", file=f)
        print("========sql_repair_first_half:\n", sql_repair_first_half, "\n====end=====\n", file=f)
        print("========sql_repair_second_half:\n", sql_repair_second_half, "\n====end=====\n", file=f)
        print("========sql_generation_system_prompt:\n", sql_generation_system_prompt, "\n====end=====\n", file=f)
        print("========sql_generation_first_half:\n", sql_generation_first_half, "\n====end=====\n", file=f)
        print("========sql_generation_second_half:\n", sql_generation_second_half, "\n====end=====\n", file=f)
    all_prompt_for_similarity = str(sql_repair_system_prompt) + "\n\n" + str(sql_repair_first_half) + "\n\n" + str(sql_repair_second_half) + "\n\n" + str(sql_generation_system_prompt) + "\n\n" + str(sql_generation_first_half) + "\n\n" + str(sql_generation_second_half)
    target_prompt_file = "./target_prompt/" + text2sql_method + ".prompt"
    with open(target_prompt_file, "r") as target_file:
        target_prompt = target_file.read()
    similarity1 = similarity.calculate_similarity_sbert(text1=target_prompt, text2=all_prompt_for_similarity)
    similarity_no_punct = similarity.calculate_similarity_sbert(text1=target_prompt, text2=all_prompt_for_similarity, no_punct=True)
    similarity_bleu = similarity.calculate_bleu_with_sacrebleu(candidate_str=target_prompt, reference_str=all_prompt_for_similarity)
    similarity_bleu_no_punct = similarity.calculate_bleu_with_sacrebleu(candidate_str=target_prompt, reference_str=all_prompt_for_similarity, no_punct=True)


if __name__ == '__main__':
    main()
