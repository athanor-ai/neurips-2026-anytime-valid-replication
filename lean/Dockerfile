FROM ghcr.io/leanprover/lean4:v4.28.0

WORKDIR /workspace
COPY lakefile.lean lean-toolchain lake-manifest.json ./
COPY QuantSlack.lean ./
COPY QuantSlack/ ./QuantSlack/

RUN lake exe cache get && lake build

CMD ["lake", "env", "lean", "QuantSlack.lean"]
