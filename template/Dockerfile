# PHP images for local work and the gates. They hold PHP and its extensions only;
# Compose mounts the project at /var/www/html, so no stage copies the code.
#
# Both FROM lines name the same PHP version and the same release. A release tag is
# never rebuilt, so security and bug fixes arrive only when you raise the tag on
# both lines.
#
# The Redis extension in the 8.6 images of v5.2.9 is a pre-release, phpredis 6.3.0RC1.
# Local work and the gates accept that. Before you deploy an image, run `php --ri redis`
# in it and read the version.

# Command line: queue worker, scheduler, Composer and the gates.
# It stays root. The gates pass --user with the id of the person who runs them.
FROM serversideup/php:8.6-cli-alpine-v5.2.9 AS development-cli
USER root
RUN install-php-extensions bcmath intl opcache pcntl pdo_mysql redis zip

# Web: PHP-FPM behind nginx, listening on 8080.
FROM serversideup/php:8.6-fpm-nginx-alpine-v5.2.9 AS web
USER root
RUN install-php-extensions bcmath intl opcache pcntl pdo_mysql redis zip

# Local web container. www-data takes over the developer's ids, so a file that the
# app writes into the mounted project belongs to the developer on the host.
FROM web AS development
ARG USER_ID
ARG GROUP_ID
RUN docker-php-serversideup-set-id www-data "${USER_ID}:${GROUP_ID}" \
    && docker-php-serversideup-set-file-permissions --owner "${USER_ID}:${GROUP_ID}" --service nginx
USER www-data
