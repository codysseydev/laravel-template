############################################
# Base image
############################################

# Server Side Up PHP images: https://serversideup.net/open-source/docker-php/
# Release tags are never rebuilt, so PHP and OS fixes arrive only when the tag is raised.
# Raise both FROM lines together.
# The 8.6 images of v5.2.9 carry phpredis 6.3.0RC1, a release candidate. That is fine for
# development and CI. Check `php --ri redis` for a stable version before you deploy this image.
FROM serversideup/php:8.6-fpm-nginx-alpine-v5.2.9 AS base

USER root
RUN install-php-extensions pdo_mysql redis intl bcmath pcntl zip opcache

############################################
# Development image
############################################
FROM base AS development

# Pass USER_ID and GROUP_ID so www-data matches the host user.
ARG USER_ID
ARG GROUP_ID

USER root
RUN docker-php-serversideup-set-id www-data $USER_ID:$GROUP_ID && \
    docker-php-serversideup-set-file-permissions --owner $USER_ID:$GROUP_ID --service nginx

USER www-data

############################################
# CI image
############################################
FROM base AS ci

USER root
RUN echo "user = www-data" >> /usr/local/etc/php-fpm.d/docker-php-serversideup-pool.conf && \
    echo "group = www-data" >> /usr/local/etc/php-fpm.d/docker-php-serversideup-pool.conf

############################################
# CLI image (queue worker, scheduler, gates)
############################################
FROM serversideup/php:8.6-cli-alpine-v5.2.9 AS development-cli

USER root
RUN install-php-extensions pdo_mysql redis intl bcmath pcntl zip opcache
