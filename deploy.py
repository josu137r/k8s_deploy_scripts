import os
import sys
from kubernetes import client, config
from utils import get_logger, release_tag

log = get_logger("deploy")

NAMESPACE = os.environ.get("DEPLOY_NAMESPACE", "staging")
KUBECONFIG_PATH = os.environ.get("KUBECONFIG_PATH", ".kube/config")
IMAGE = os.environ.get("APP_IMAGE", "registry.internal.example.com/payments/api:latest")
REPLICAS = int(os.environ.get("APP_REPLICAS", "2"))


def load_cluster():
    config.load_kube_config(config_file=KUBECONFIG_PATH)
    return client.AppsV1Api(), client.CoreV1Api()


def build_deployment(name):
    container = client.V1Container(
        name=name,
        image=IMAGE,
        ports=[client.V1ContainerPort(container_port=8080)],
    )
    template = client.V1PodTemplateSpec(
        metadata=client.V1ObjectMeta(labels={"app": name}),
        spec=client.V1PodSpec(containers=[container]),
    )
    spec = client.V1DeploymentSpec(
        replicas=REPLICAS,
        template=template,
        selector=client.V1LabelSelector(match_labels={"app": name}),
    )
    return client.V1Deployment(
        api_version="apps/v1",
        kind="Deployment",
        metadata=client.V1ObjectMeta(name=name, annotations={"release": release_tag()}),
        spec=spec,
    )


def deploy(name):
    apps, core = load_cluster()
    body = build_deployment(name)
    try:
        apps.read_namespaced_deployment(name, NAMESPACE)
        apps.replace_namespaced_deployment(name, NAMESPACE, body)
        log.info("Updated deployment %s", name)
    except client.exceptions.ApiException as err:
        if err.status == 404:
            apps.create_namespaced_deployment(NAMESPACE, body)
            log.info("Created deployment %s", name)
        else:
            raise


def status(name):
    apps, core = load_cluster()
    dep = apps.read_namespaced_deployment_status(name, NAMESPACE)
    ready = dep.status.ready_replicas or 0
    log.info("%s ready replicas: %s of %s", name, ready, REPLICAS)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: python deploy.py [deploy|status] app_name")
        sys.exit(1)
    action = sys.argv[1]
    app_name = sys.argv[2]
    if action == "deploy":
        deploy(app_name)
    elif action == "status":
        status(app_name)
    else:
        print("unknown action", action)
        sys.exit(1)
