'use strict';
'require form';
'require ui';
'require view';

function normalizeEntry(v) {
	return String(v || '').trim().replace(/^\/+|\/+$/g, '') || 'op';
}

return view.extend({
	render() {
		const map = new form.Map('op-entry', _('安全入口'),
			_('自定义 LuCI 管理入口。启用后仅可通过下方设置的入口路径访问管理页面，默认路径 /cgi-bin/luci 与网站根目录 / 均返回 403。'));
		this.map = map;

		const s = map.section(form.NamedSection, 'main', 'op-entry', _('安全入口设置'));

		let o = s.option(form.Flag, 'enabled', _('启用安全入口'));
		o.enabled = '1';
		o.disabled = '0';
		o.default = '0';
		o.rmempty = false;
		o.description = _('开启后启用入口门禁；关闭后恢复标准 /cgi-bin/luci 访问。');

		o = s.option(form.Value, 'entry', _('自定义入口路径'));
		o.default = '/op';
		o.placeholder = '/op';
		o.rmempty = false;
		o.description = _('支持 1–32 位字母、数字、下划线或连字符，例如 /op、/myadmin。保存并应用后会自动跳转到新入口。');

		o.validate = function(section_id, value) {
			const v = normalizeEntry(value);
			if (v.length > 32 || !/^[A-Za-z0-9_-]+$/.test(v))
				return _('入口仅支持 1–32 位字母、数字、下划线或连字符');
			return true;
		};
		o.write = function(section_id, value) {
			return this.map.data.set(this.map.config, section_id, 'entry', '/' + normalizeEntry(value));
		};

		return map.render().then((node) => {
			const enabled = map.data.get('op-entry', 'main', 'enabled');
			const entry = '/' + normalizeEntry(map.data.get('op-entry', 'main', 'entry'));
			const url = location.protocol + '//' + location.host + entry + '/';

			const info = E('div', { class: 'cbi-section' }, [
				E('h3', {}, _('当前状态')),
				E('p', {}, [
					String(enabled) === '1' ? _('已启用') : _('未启用'),
					' · ',
					_('入口地址：'),
					E('a', { href: url }, url)
				]),
				E('p', { class: 'cbi-section-descr' },
					_('提示：启用前请先收藏入口地址；关闭安全入口后可直接使用 /cgi-bin/luci/ 登录。网站根目录 / 始终返回 403。'))
			]);

			node.insertBefore(info, node.firstChild);
			return node;
		});
	},

	handleSave(ev) {
		return this.map.save(null, true);
	},

	handleSaveApply(ev, mode) {
		return this.map.save(null, true)
			.then(() => ui.changes.apply(mode == '0'))
			.then(() => {
				const enabled = this.map.data.get('op-entry', 'main', 'enabled');
				const entry = '/' + normalizeEntry(this.map.data.get('op-entry', 'main', 'entry'));
				const url = location.protocol + '//' + location.host + entry + '/';
				if (String(enabled) === '1') {
					ui.addTimeLimitedNotification(_('安全入口已生效'), [E('p', {}, [E('a', { href: url }, url)])], 8000, 'info');
					setTimeout(() => { location.href = url; }, 1500);
				} else {
					ui.addTimeLimitedNotification(_('安全入口已关闭'), [E('p', {}, _('可通过 /cgi-bin/luci/ 访问管理页面'))], 6000, 'info');
				}
			});
	}
});
