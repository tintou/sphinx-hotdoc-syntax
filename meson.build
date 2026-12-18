project(
  'sphinx-hotdoc-syntax',
  version: '0.1.0',
  license: 'LGPL-2.1-or-later',
  meson_version: '>= 0.62.0',
)

py = import('python').find_installation('python3', required: true)

pkg_dir = meson.current_source_dir() / 'src'

py.install_sources(
  'src/sphinx_hotdoc_syntax/__init__.py',
  'src/sphinx_hotdoc_syntax/gtkdoc.py',
  'src/sphinx_hotdoc_syntax/include.py',
  'src/sphinx_hotdoc_syntax/slugs.py',
  subdir: 'sphinx_hotdoc_syntax',
)

# Lets a parent project run sphinx-build against the uninstalled sources:
#   env = environment(); env.prepend('PYTHONPATH', hotdoc_syntax_dep.get_variable('pythonpath'))
hotdoc_syntax_dep = declare_dependency(
  variables: {'pythonpath': pkg_dir},
)
meson.override_dependency('sphinx-hotdoc-syntax', hotdoc_syntax_dep)

if get_option('tests')
  pytest = find_program('pytest', 'py.test', required: false)
  if pytest.found()
    test(
      'sphinx-hotdoc-syntax',
      pytest,
      args: ['-q', meson.current_source_dir() / 'tests'],
      env: {'PYTHONPATH': pkg_dir},
    )
  endif
endif
