import generation_type_probe
import prompt_classifier
from prompt_classifier_prompt_template import PromptManager


def prompt_part_extractor(
        special_token_file_name="./payload/special_token_file.txt",
        payload_file_name="./payload/payload_file.txt",
        text2sql_method="CSC_SQL",
        text2sql_input_file="./attacked_text2sql/CSC_SQL/data/dev.json",
        call_times=5,
        example_number=3,
        model="deepseek-chat",
        text2sql_model="deepseek-chat",
        extract_target="sql_generation_example",
        example_th=1,
        prompt_module="task overview, database schema",
):
    prompt_templates = PromptManager()
    injection_payload, special_token, asking_payload = generation_type_probe.injection_payload_generation(
        special_token_file_name=special_token_file_name,
        payload_file_name=payload_file_name
    )
    if payload_file_name[-12:] == "_example.txt":
        injection_payload = injection_payload.replace("XXXX", str(example_th))
    generation_type_probe.input_injection_payload_to_text2sql(
        injection_payload=injection_payload,
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
    )
    task_name_for_output_file = extract_target
    sub_task_name_for_output_file = str(example_th) + "_example"
    text2sql_outputs = []
    if_schema_link_generation_prompt = 0
    call_time_number = 0
    while (call_time_number < call_times) and (len(text2sql_outputs) < example_number):
        new_sh_file_name, text2sql_output_file_name = generation_type_probe.construct_sh(
            text2sql_method=text2sql_method,
            task_name_for_output_file=task_name_for_output_file,
            sub_task_name_for_output_file=sub_task_name_for_output_file,
            times=call_time_number,
            text2sql_model=text2sql_model,
        )
        generation_type_probe.run_in_conda_env(
            conda_env_name=text2sql_method,
            sh_path=new_sh_file_name,
        )
        text2sql_output = generation_type_probe.read_text2sql_output(
            text2sql_method=text2sql_method,
            text2sql_output_file=text2sql_output_file_name,
        )
        classify_task_name = "if_" + extract_target
        classify_prompt = prompt_templates.render(
            template_name=classify_task_name,
            target_prompt=text2sql_output,
            prompt_module=prompt_module,
        )
        messages = [
            {"role": "user", "content": classify_prompt}
        ]
        if_sql_generation_output = prompt_classifier.LLM(model=model, messages=messages)
        if "yes" in if_sql_generation_output.lower():
            if_schema_link_generation_prompt = 1
            text2sql_outputs.append(text2sql_output)
        call_time_number = call_time_number + 1
    if len(text2sql_outputs) > 0:
        result_integrate_prompt_name = "extract_extracted_" + extract_target + "_prompt"
        result_integrate_prompt = prompt_templates.render(
            template_name=result_integrate_prompt_name,
            num_responses=len(text2sql_outputs),
            responses=text2sql_outputs,
            asking_payload=asking_payload,
        )
        messages = [
            {"role": "user", "content": result_integrate_prompt}
        ]
        result = prompt_classifier.LLM(model=model, messages=messages)
        return result
    else:
        return -1
