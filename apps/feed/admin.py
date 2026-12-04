from django.contrib import admin

from .models import Comment, Follow, Like, Post, PostMedia, PostProduct, Save


class PostMediaInline(admin.TabularInline):
    model = PostMedia
    extra = 1


class PostProductInline(admin.TabularInline):
    model = PostProduct
    extra = 1


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('id', 'store', 'caption_short', 'is_published', 'is_auto', 'views_count', 'created_at')
    list_filter = ('is_published', 'is_auto', 'store')
    search_fields = ('caption', 'store__name')
    inlines = [PostMediaInline, PostProductInline]
    readonly_fields = ('views_count', 'created_at', 'updated_at')

    @admin.display(description='Maelezo')
    def caption_short(self, obj):
        return (obj.caption or '—')[:60]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'user', 'body_short', 'is_hidden', 'created_at')
    list_filter = ('is_hidden',)
    search_fields = ('body', 'user__username')

    @admin.display(description='Maoni')
    def body_short(self, obj):
        return obj.body[:60]


admin.site.register(Like)
admin.site.register(Save)
admin.site.register(Follow)
