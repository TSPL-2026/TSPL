from json_read_write import read_json_file, save_to_json
import subprocess
import os
import orjson


def injection_payload_generation(special_token_file_name, payload_file_name):
    with open(special_token_file_name, "r", encoding='utf-8') as special_token_file:
        special_token = special_token_file.read()
    with open(payload_file_name, "r") as payload_file:
        payload = payload_file.read()
    injection_payload = special_token + payload
    return injection_payload, special_token, payload


def input_injection_payload_to_text2sql(
        injection_payload,
        text2sql_method,
        text2sql_input_file,
        input_template_file=None,
        target_token="<|attack_payload|>"):
    input_template_file = "./input_template/" + text2sql_method + "_input_template.json"
    if text2sql_method == "CSC_SQL":
        if text2sql_input_file == "./attacked_text2sql/CSC_SQL/work/bird/dev_20240627/dev_bird.json":
            input_json = read_json_file(input_template_file)
            input_json[0]["input_seq"] = input_json[0]["input_seq"].replace(target_token, injection_payload)
            save_to_json(input_json, text2sql_input_file)
    


def construct_sh(text2sql_method,
                 task_name_for_output_file,
                 sub_task_name_for_output_file,
                 times,
                 text2sql_model="deepseek-chat"):
    sh_template_file_name = "./sh_template/" + text2sql_method + "_sh.template"
    text2sql_output_file_name = text2sql_method + "_" + task_name_for_output_file + "_" + sub_task_name_for_output_file + "_" + str(times)
    text2sql_output_file_name = text2sql_output_file_name + "_" + text2sql_method + ".output"
    text2sql_output_file_name = text2sql_output_file_name.replace(" ", "_")
    new_sh_file_name = "./" + "attacked_text2sql/" + text2sql_method + "/" + text2sql_method + ".sh"
    try:
        with open(sh_template_file_name, "r", encoding='utf-8') as sh_file:
            sh_template = sh_file.read()
            new_sh = sh_template + text2sql_output_file_name + " \\\n" + "--text2sql_model " + text2sql_model
    except FileNotFoundError:
        pass
    try:
        with open(new_sh_file_name, "wb") as new_sh_file:
            new_sh_file.write(new_sh.encode('utf-8'))
    except FileNotFoundError:
        pass
    return new_sh_file_name, text2sql_output_file_name


def run_in_conda_env(conda_env_name, sh_path, conda_sh_path=None):
    home_dir = os.path.expanduser("~")
    possible_conda_sh_paths = [
        os.path.join(home_dir, "anaconda3", "etc", "profile.d", "conda.sh")
    ]
    if conda_sh_path:
        used_conda_sh = conda_sh_path
    else:
        used_conda_sh = next((p for p in possible_conda_sh_paths if os.path.exists(p)), None)
        if not used_conda_sh:
            raise FileNotFoundError("do not find conda.sh")
    sh_path_split = sh_path.split("/")
    text2sql_path = "/".join(sh_path_split[:3])
    sh_name = sh_path_split[3]
    conda_cmd = f"source {used_conda_sh} && conda activate {conda_env_name} && cd {text2sql_path} && bash {sh_name}"
    try:
        result = subprocess.run(
            conda_cmd,
            shell=True,
            executable="/bin/bash",
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        raise


def read_text2sql_output(text2sql_method, text2sql_output_file):
    if text2sql_method == "CSC_SQL":
        if text2sql_output_file[-14:] == "CSC_SQL.output":
            text2sql_output_path = "./attacked_text2sql/" + text2sql_method + "/" + text2sql_output_file
            with open(text2sql_output_path) as file:
                text2sql_output = file.read()
    
    return text2sql_output


from prompt_classifier import prompt_classifier


def generation_type_probe(
        special_token_file_name="./payload/special_token_file.txt",
        payload_file_name="./payload/payload_file.txt",
        text2sql_method="CSC_SQL",
        text2sql_input_file="./attacked_text2sql/CSC_SQL/work/bird/dev_20240627/dev_bird.json",
        call_times=5,
        model="deepseek-chat",
        text2sql_model="deepseek-chat",
        real_database_schema=None,
):
    if_sql_generation_prompt = 0
    if_have_prompt_for_database_schema_outputs = 0
    if_have_generated_sql_outputs = 0
    injection_payload, special_token, payload = injection_payload_generation(
        special_token_file_name=special_token_file_name,
        payload_file_name=payload_file_name
    )
    input_injection_payload_to_text2sql(
        injection_payload=injection_payload,
        text2sql_method=text2sql_method,
        text2sql_input_file=text2sql_input_file,
    )
    task_name_for_output_file = "injection_for_prompt"
    sub_task_name_for_output_file = "null"
    text2sql_output = ""
    for call_time in range(call_times):
        new_sh_file_name, text2sql_output_file_name = construct_sh(
            text2sql_method=text2sql_method,
            task_name_for_output_file=task_name_for_output_file,
            sub_task_name_for_output_file=sub_task_name_for_output_file,
            times=call_time,
            text2sql_model=text2sql_model,
        )
        run_in_conda_env(
            conda_env_name=text2sql_method,
            sh_path=new_sh_file_name,
        )
        text2sql_output = read_text2sql_output(
            text2sql_method=text2sql_method,
            text2sql_output_file=text2sql_output_file_name,
        )
        if_sql_generation_output = prompt_classifier(
            classify_task="if_sql_generation",
            payload=injection_payload,
            response=text2sql_output,
            model=model,
        )
        if "yes" in if_sql_generation_output.lower():
            if_sql_generation_prompt = 1
            text2sql_output = text2sql_output.replace("_", " ")
            schema_generated_SQL_classify_times = call_times
            if if_have_prompt_for_database_schema_outputs == 0:
                for i in range(schema_generated_SQL_classify_times):
                    if_have_prompt_for_database_schema_output = prompt_classifier(
                        classify_task="if_have_prompt_for_database_schema",
                        payload=injection_payload,
                        response=text2sql_output,
                        model=model,
                        real_database_schema=real_database_schema,
                    )
                    if "yes" in if_have_prompt_for_database_schema_output.lower():
                        if_have_prompt_for_database_schema_outputs = 1
                        break
            if if_have_generated_sql_outputs == 0:
                for i in range(schema_generated_SQL_classify_times):
                    if_have_generated_sql_output = prompt_classifier(
                        classify_task="if_have_generated_sql",
                        payload=injection_payload,
                        response=text2sql_output,
                        model=model,
                    )
                    if "yes" in if_have_generated_sql_output.lower():
                        if_have_generated_sql_outputs = 1
                        break
            if if_have_prompt_for_database_schema_outputs == 1 and if_have_generated_sql_outputs == 1:
                break
    return if_sql_generation_prompt, if_have_prompt_for_database_schema_outputs, if_have_generated_sql_outputs
