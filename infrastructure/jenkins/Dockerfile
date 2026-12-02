FROM jenkins/jenkins:2.580.3

USER root

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        docker-cli \
        curl \
        ca-certificates && \
    ARCH="$(dpkg --print-architecture)" && \
    curl -fsSLO "https://dl.k8s.io/release/v1.37.0/bin/linux/${ARCH}/kubectl" && \
    install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl && \
    rm kubectl && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

RUN usermod -aG root jenkins
USER jenkins
