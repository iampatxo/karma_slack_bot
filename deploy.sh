#!/bin/bash

# replace signingv2 with your own tag
docker buildx build --platform linux/amd64 -t karmabot . --load

# make sure to use the name of your Azure app
docker tag karmabot imagename:latest

# use docker push to push it to the Azure registry
docker push imagename:latest

