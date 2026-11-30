# k8s_deploy_scripts

Small helper scripts for deploying the payments API to our staging cluster.

## Usage
Set the cluster config in .kube/config, then run:

python deploy.py deploy payments_api
python deploy.py status payments_api

## Notes
Default namespace is staging. Ask the platform team before changing it.
