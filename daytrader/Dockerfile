# DayTrader Docker Image
# Based on WildFly with DayTrader application

FROM quay.io/wildfly/wildfly:28.0.1.Final-jdk17

LABEL maintainer="Apache DayTrader"
LABEL description="Apache DayTrader benchmark application on WildFly"

# Set environment variables
ENV WILDFLY_HOME=/opt/jboss/wildfly
ENV DAYTRADER_HOME=/opt/daytrader
ENV DAYTRADER_VERSION=3.1.0

# Install required packages
USER root
# CentOS 7 is EOL, replace repo files with vault.centos.org
RUN rm -f /etc/yum.repos.d/*.repo && \
    echo '[base]' > /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'name=CentOS-7 - Base - vault.centos.org' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'baseurl=http://vault.centos.org/7.9.2009/os/\$basearch/' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'gpgcheck=0' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'enabled=1' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo '[updates]' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'name=CentOS-7 - Updates - vault.centos.org' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'baseurl=http://vault.centos.org/7.9.2009/updates/\$basearch/' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'gpgcheck=0' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'enabled=1' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo '[extras]' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'name=CentOS-7 - Extras - vault.centos.org' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'baseurl=http://vault.centos.org/7.9.2009/extras/\$basearch/' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'gpgcheck=0' >> /etc/yum.repos.d/CentOS-Base.repo && \
    echo 'enabled=1' >> /etc/yum.repos.d/CentOS-Base.repo && \
    yum install -y \
    wget \
    curl \
    unzip \
    git \
    java-17-openjdk-devel \
    && yum clean all

# Install Maven manually (not available in CentOS 7 repos)
RUN wget --no-check-certificate https://archive.apache.org/dist/maven/maven-3/3.9.6/binaries/apache-maven-3.9.6-bin.tar.gz -O /tmp/maven.tar.gz && \
    tar -xzf /tmp/maven.tar.gz -C /opt && \
    ln -s /opt/apache-maven-3.9.6 /opt/maven && \
    rm /tmp/maven.tar.gz

ENV PATH=/opt/maven/bin:$PATH

# Create DayTrader directory
RUN mkdir -p ${DAYTRADER_HOME}

WORKDIR ${DAYTRADER_HOME}

# Download pre-built DayTrader EAR from Apache TomEE distribution
RUN wget --no-check-certificate https://archive.apache.org/dist/tomee/tomee-9.1.2/apache-tomee-9.1.2-plume.tar.gz -O /tmp/tomee.tar.gz && \
    tar -xzf /tmp/tomee.tar.gz -C /tmp && \
    find /tmp/apache-tomee-* -name "daytrader*.ear" -type f -exec cp {} ${DAYTRADER_HOME}/daytrader.ear \; && \
    rm -rf /tmp/tomee.tar.gz /tmp/apache-tomee-*

# Copy configuration files
COPY config/standalone.xml ${WILDFLY_HOME}/standalone/configuration/standalone.xml
COPY scripts/init.sh ${DAYTRADER_HOME}/init.sh

# Make init script executable
RUN chmod +x ${DAYTRADER_HOME}/init.sh

# Create necessary directories
RUN mkdir -p ${WILDFLY_HOME}/standalone/deployments && \
    mkdir -p ${WILDFLY_HOME}/standalone/data

# Expose ports
# 8080 - HTTP
# 8443 - HTTPS
# 9990 - Management Console
EXPOSE 8080 8443 9990

# Set working directory
WORKDIR ${WILDFLY_HOME}

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8080/daytrader || exit 1

# Start WildFly
CMD ["/opt/jboss/wildfly/bin/standalone.sh", "-b", "0.0.0.0", "-bmanagement", "0.0.0.0"]
