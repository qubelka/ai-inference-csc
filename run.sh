#!/bin/bash
#SBATCH --job-name=prompting
#SBATCH --output logs/translation.out
#SBATCH --error logs/translation.err
#SBATCH --partition=dev-g
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=56
#SBATCH --gpus-per-node=8
#SBATCH --mem=480G
#SBATCH --time=01:00:00

module use /appl/local/csc/modulefiles/
module load pytorch/2.5

# Where to store the huge models
# For example Deepseek-R1-Distill-Llama-70B requires 132GB
export HF_HOME=hf-cache

# Where to store the vLLM server log
VLLM_LOG=vllm-logs/${SLURM_JOB_ID}.log
mkdir -p $(dirname $VLLM_LOG)

MODEL="LumiOpen/Llama-Poro-2-70B-Instruct"
CHAT_TEMPLATE="poro_chat_template.jinja"

python -m vllm.entrypoints.openai.api_server --model=$MODEL \
       --tensor-parallel-size 8 \
       --pipeline-parallel-size 1 \
       --gpu-memory-utilization=0.95 \
       --max-model-len 4096 \
       --enforce-eager \
       --chat-template $CHAT_TEMPLATE > $VLLM_LOG &

VLLM_PID=$!

echo "Starting vLLM process $VLLM_PID - logs go to $VLLM_LOG"

# Wait until vLLM is running properly
sleep 20
while ! curl localhost:8000 >/dev/null 2>&1
do
    # catch if vllm has crashed
    if [ -z "$(ps --pid $VLLM_PID --no-headers)" ]; then
        exit
    fi
    sleep 10
done

python prompt_vllm.py --model "$MODEL"

# To stop job after we have run what we want kill it
kill $VLLM_PID

# ... if we want to leave it running instead, don't kill but wait
# wait

