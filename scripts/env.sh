# WildFrame names for Cloud Shell, no keys in here
# load with: source <(curl -s https://raw.githubusercontent.com/ashrafsyed7/com769-wildframe/main/scripts/env.sh)

az account set --subscription "Azure for Students"
# apps and storage in norwayeast, cosmos in germanywestcentral (canada had no cosmos capacity,
# germany blocks container apps environments), AI services stay in canadacentral
export RG=rg-wildframe LOC=norwayeast APP=wildframe SUFFIX=aw26
export ST=stwildframenoe COSMOS=cosmos-wildframe-gwc ENV=cae-${APP} LAW=log-wildframe
export VISION=vision-${APP}-${SUFFIX} SAFETY=safety-${APP}-${SUFFIX}
export GH_USER=ashrafsyed7 REPO=com769-wildframe
export API=${APP}-api JOB=${APP}-worker JOB_Q=transcode-jobs

# pulls connection strings into variables quietly, only lengths get printed
wf_secrets() {
  export STORAGE_CONN=$(az storage account show-connection-string -n $ST -g $RG -o tsv)
  export COSMOS_CONN=$(az cosmosdb keys list -n $COSMOS -g $RG --type connection-strings --query "connectionStrings[0].connectionString" -o tsv)
  export VISION_KEY=$(az cognitiveservices account keys list -n $VISION -g $RG --query key1 -o tsv 2>/dev/null)
  export SAFETY_KEY=$(az cognitiveservices account keys list -n $SAFETY -g $RG --query key1 -o tsv 2>/dev/null)
  echo "loaded: storage ${#STORAGE_CONN}, cosmos ${#COSMOS_CONN}, vision ${#VISION_KEY}, safety ${#SAFETY_KEY} chars"
}
echo "WildFrame env set: $RG in $LOC"
