FROM mambaorg/micromamba:1.5.6

LABEL maintainer="nih-nlm"
LABEL org.opencontainers.image.title="gene-symbol-cde"
LABEL org.opencontainers.image.licenses="MIT"

USER root:root

RUN apt-get update && \
    apt-get install -y procps && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app/gene-symbol-cde
COPY --chown=mambauser:mambauser . /app/gene-symbol-cde

USER mambauser:mambauser

ENV MAMBA_ROOT_PREFIX=/opt/conda \
    PATH=/opt/conda/bin:$PATH \
    DEBIAN_FRONTEND=noninteractive

RUN micromamba install -y -n base -c conda-forge python=3.12 pip && \
    micromamba clean --all --yes

RUN python -m pip install --no-cache-dir .

# No ENTRYPOINT, so platforms that start a task with "bash -c ..." work.
CMD ["gene-symbol-cde", "--help"]
