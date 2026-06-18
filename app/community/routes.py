from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from . import community_bp
from app.models import Post, Comment, User
from app.extensions import db
from app.services.notification_service import notify_comment_replied

@community_bp.route('/')
def index():
    """交流社区主页"""
    search_query = request.args.get('q', '')
    if search_query:
        posts = Post.query.filter(Post.title.ilike(f'%{search_query}%') | Post.content.ilike(f'%{search_query}%')).order_by(Post.created_at.desc()).all()
    else:
        posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template('community/index.html', posts=posts, search_query=search_query)

@community_bp.route('/post/<int:post_id>')
def post_detail(post_id):
    """帖子详情页"""
    post = Post.query.get_or_404(post_id)
    # 所有评论同级独立，仅按时间排序；回复关系仅用于展示“回复对象”
    rows = Comment.query.filter_by(post_id=post.id).order_by(Comment.created_at.desc()).all()
    user_ids = {c.author_id for c in rows}
    users = User.query.filter(User.id.in_(user_ids)).all() if user_ids else []
    user_map = {u.id: u for u in users}
    row_map = {c.id: c for c in rows}

    comments = [{
        'id': c.id,
        'author_id': c.author_id,
        'author_username': user_map[c.author_id].username if c.author_id in user_map else '匿名用户',
        'author_role': user_map[c.author_id].role if c.author_id in user_map else 'tenant',
        'created_at': c.created_at,
        'content': c.content,
        'reply_target_name': user_map[row_map[c.parent_comment_id].author_id].username if c.parent_comment_id in row_map and row_map[c.parent_comment_id].author_id in user_map else None,
    } for c in rows]

    return render_template('community/post_detail.html', post=post, comments=comments)

@community_bp.route('/post/create', methods=['GET', 'POST'])
@login_required
def create_post():
    """发布新帖"""
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        
        if not title or not content:
            flash('标题和内容不能为空', 'danger')
            return redirect(url_for('community.create_post'))
            
        new_post = Post(title=title, content=content, author_id=current_user.id)
        db.session.add(new_post)
        db.session.commit()
        flash('发布成功！', 'success')
        return redirect(url_for('community.index'))
        
    return render_template('community/create_post.html')

@community_bp.route('/post/<int:post_id>/comment', methods=['POST'])
@login_required
def add_comment(post_id):
    """添加评论（支持回复某条评论）"""
    post = Post.query.get_or_404(post_id)
    content = (request.form.get('content') or '').strip()
    reply_to_id = request.form.get('reply_to_id', type=int)

    if not content:
        flash('评论内容不能为空', 'danger')
        return redirect(url_for('community.post_detail', post_id=post_id))

    parent_comment_id = None
    if reply_to_id:
        parent = Comment.query.filter_by(id=reply_to_id, post_id=post.id).first()
        if not parent:
            flash('回复目标不存在', 'danger')
            return redirect(url_for('community.post_detail', post_id=post_id))
        parent_comment_id = parent.id
        
    new_comment = Comment(
        content=content,
        post_id=post_id,
        author_id=current_user.id,
        parent_comment_id=parent_comment_id
    )
    db.session.add(new_comment)
    db.session.commit()

    if parent_comment_id:
        # 通知被回复的评论作者
        parent_comment = Comment.query.get(parent_comment_id)
        if parent_comment and parent_comment.author_id != current_user.id:
            notify_comment_replied(post_id, parent_comment.author_id, current_user.username)
        flash('回复成功！', 'success')
    else:
        flash('评论成功！', 'success')
    return redirect(url_for('community.post_detail', post_id=post_id))


# ========== 新增：评论回复 API ==========
@community_bp.route('/post/<int:post_id>/comment/<int:comment_id>/reply', methods=['POST'])
@login_required
def reply_comment(post_id, comment_id):
    """兼容旧接口：回复评论"""
    Post.query.get_or_404(post_id)
    parent_comment = Comment.query.filter_by(id=comment_id, post_id=post_id).first_or_404()
    
    payload = request.get_json(silent=True) or {}
    content = (request.form.get('content') or payload.get('content') or '').strip()
    
    if not content:
        error_msg = '回复内容不能为空'
        if request.is_json:
            return jsonify({'error': error_msg}), 400
        flash(error_msg, 'danger')
        return redirect(url_for('community.post_detail', post_id=post_id))
    
    # 创建回复
    reply = Comment(
        content=content,
        post_id=post_id,
        author_id=current_user.id,
        parent_comment_id=parent_comment.id
    )
    
    db.session.add(reply)
    db.session.commit()
    
    # 通知被回复的评论作者
    if parent_comment.author_id != current_user.id:
        notify_comment_replied(post_id, parent_comment.author_id, current_user.username)
    
    if request.is_json:
        return jsonify({
            'message': '回复成功',
            'comment_id': reply.id
        }), 201
    
    flash('回复成功！', 'success')
    return redirect(url_for('community.post_detail', post_id=post_id))


@community_bp.route('/post/<int:post_id>/comment/<int:comment_id>/replies', methods=['GET'])
def get_comment_replies(post_id, comment_id):
    """兼容旧接口：获取某条评论的直接回复"""
    Post.query.get_or_404(post_id)
    Comment.query.filter_by(id=comment_id, post_id=post_id).first_or_404()
    
    replies = Comment.query.filter_by(post_id=post_id, parent_comment_id=comment_id).order_by(Comment.created_at.asc()).all()
    
    result = []
    for r in replies:
        result.append({
            'id': r.id,
            'author_id': r.author_id,
            'author_name': r.author.username if r.author else '匿名用户',
            'content': r.content,
            'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    return jsonify({'total': len(result), 'replies': result}), 200


# ========== 新增：删除评论 API ==========
@community_bp.route('/comment/<int:comment_id>', methods=['DELETE', 'POST'])
@login_required
def delete_comment(comment_id):
    """删除评论 - 只能删除自己的评论/回复"""
    comment = Comment.query.get_or_404(comment_id)
    
    # 权限检查：只能删除自己的内容
    if current_user.id != comment.author_id:
        error_msg = '您无权删除此评论'
        if request.method == 'DELETE':
            return jsonify({'error': error_msg}), 403
        flash(error_msg, 'danger')
        return redirect(url_for('community.post_detail', post_id=comment.post_id))
    
    post_id = comment.post_id

    # 评论间保持独立：删除被回复对象时，仅清空指向它的引用，不级联删除其他评论
    Comment.query.filter_by(parent_comment_id=comment.id).update(
        {Comment.parent_comment_id: None},
        synchronize_session=False
    )

    db.session.delete(comment)
    db.session.commit()
    
    if request.method == 'DELETE':
        return jsonify({'message': '评论删除成功'}), 200
    
    flash('评论已删除', 'success')
    return redirect(url_for('community.post_detail', post_id=post_id))


# ========== 新增：删除帖子 API ==========
@community_bp.route('/post/<int:post_id>', methods=['DELETE', 'POST'])
@login_required
def delete_post(post_id):
    """删除帖子 - 只能删除自己的或管理员删除任何帖子"""
    post = Post.query.get_or_404(post_id)
    
    # 权限检查
    if current_user.id != post.author_id and current_user.role != 'admin':
        error_msg = '您无权删除此帖子'
        if request.method == 'DELETE':
            return jsonify({'error': error_msg}), 403
        flash(error_msg, 'danger')
        return redirect(url_for('community.post_detail', post_id=post_id))
    
    db.session.delete(post)
    db.session.commit()
    
    if request.method == 'DELETE':
        return jsonify({'message': '帖子删除成功'}), 200
    
    flash('帖子已删除', 'success')
    return redirect(url_for('community.index'))
