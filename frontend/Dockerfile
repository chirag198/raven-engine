FROM nginx:alpine

# Copy configuration first (changes less often)
COPY nginx.conf /etc/nginx/conf.d/

# Remove default nginx config
RUN rm -f /etc/nginx/conf.d/default.conf

# Copy web files last (changes most often)
COPY www/ /usr/share/nginx/html/

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]