> Source: official Odoo 18.0 coding guidelines - https://raw.githubusercontent.com/odoo/documentation/18.0/content/contributing/development/coding_guidelines.rst

# XML files

**Contents:** Format - XML IDs and naming - Inheriting XML - Always-invisible field carries a comment - Inheriting QWeb templates

## Format

To declare a record in XML, the **record** notation (using *<record>*) is recommended:

- Place `id` attribute before `model`
- For field declaration, `name` attribute is first. Then place the *value* either in the `field`
  tag, either in the `eval` attribute, and finally other attributes (widget, options, ...) ordered
  by importance.
- Try to group the record by model. In case of dependencies between action/menu/views, this
  convention may not be applicable.
- Use naming convention defined at the next point
- The tag *<data>* is only used to set not-updatable data with `noupdate=1`. If there is only
  not-updatable data in the file, the `noupdate=1` can be set on the `<odoo>` tag and do not set a
  `<data>` tag.

```xml
<record id="view_id" model="ir.ui.view">
    <field name="name">view.name</field>
    <field name="model">object_name</field>
    <field name="priority" eval="16"/>
    <field name="arch" type="xml">
        <list>
            <field name="my_field_1"/>
            <field name="my_field_2" string="My Label" widget="statusbar" statusbar_visible="draft,sent,progress,done" />
        </list>
    </field>
</record>
```

Odoo supports custom tags acting as syntactic sugar:

- menuitem: use it as a shortcut to declare a `ir.ui.menu`
- template: use it to declare a QWeb View requiring only the `arch` section of the view.

These tags are preferred over the *record* notation.

## XML IDs and naming

### Security, View and Action

Use the following pattern :

- For a menu: `<model_name>_menu`, or `<model_name>_menu_<do_stuff>` for submenus.
- For a view: `<model_name>_view_<view_type>`, where *view_type* is `kanban`, `form`, `list`,
  `search`, ...
- For an action: the main action respects `<model_name>_action`. Others are suffixed with
  `_<detail>`, where *detail* is a lowercase string briefly explaining the action. This is used
  only if multiple actions are declared for the model.
- For window actions: suffix the action name by the specific view information like
  `<model_name>_action_view_<view_type>`.
- For a group: `group_<mod>_<group_name>`, the form core's own groups take
  (`stock.group_stock_user`), where *mod* is the module's short name and *group_name* is the
  name of the group, generally 'user', 'manager', ... Plugin rule: the upstream text's
  `<module_name>_group_<group_name>` is not followed.
- For a rule: `<model_name>_rule_<concerned_group>` where *concerned_group* is the short name of
  the concerned group ('user' for the 'group_<mod>_user', 'public' for public user, 'company'
  for multi-company rules, ...).

Name should be identical to xml id with dots replacing underscores. Actions should have a real
naming as it is used as display name.

```xml
<!-- views  -->
<record id="model_name_view_form" model="ir.ui.view">
    <field name="name">model.name.view.form</field>
    ...
</record>

<record id="model_name_view_kanban" model="ir.ui.view">
    <field name="name">model.name.view.kanban</field>
    ...
</record>

<!-- actions -->
<record id="model_name_action" model="ir.act.window">
    <field name="name">Model Main Action</field>
    ...
</record>

<record id="model_name_action_child_list" model="ir.actions.act_window">
    <field name="name">Model Access Children</field>
</record>

<!-- menus and sub-menus -->
<menuitem
    id="model_name_menu_root"
    name="Main Menu"
    sequence="5"
/>
<menuitem
    id="model_name_menu_action"
    name="Sub Menu 1"
    parent="module_name.module_name_menu_root"
    action="model_name_action"
    sequence="10"
/>

<!-- security -->
<record id="group_module_name_user" model="res.groups">
    ...
</record>

<record id="model_name_rule_public" model="ir.rule">
    ...
</record>

<record id="model_name_rule_company" model="ir.rule">
    ...
</record>
```

## Inheriting XML

Xml Ids of inheriting views should use the same ID as the original record. It helps finding all
inheritance at a glance. As final Xml Ids are prefixed by the module that creates them there is no
overlap.

Naming should contain an `.inherit.{details}` suffix to ease understanding the override purpose
when looking at its name.

```xml
<record id="model_view_form" model="ir.ui.view">
    <field name="name">model.view.form.inherit.module2</field>
    <field name="inherit_id" ref="module1.model_view_form"/>
    ...
</record>
```

New primary views do not require the inherit suffix as those are new records based upon the first
one.

```xml
<record id="module2.model_view_form" model="ir.ui.view">
    <field name="name">model.view.form.module2</field>
    <field name="inherit_id" ref="module1.model_view_form"/>
    <field name="mode">primary</field>
    ...
</record>
```

## Always-invisible field carries a comment

> Plugin rule (not in the upstream text):

In every view type (form, list, kanban, search and the others), a `<field>` whose `invisible` or
`column_invisible` is the constant `"1"` or `"True"` carries an XML comment on the line right
AFTER its tag, one comment per field, stating why the field must stay in the view:

```xml
<field name="company_id" invisible="1"/>
<!-- company_id is read by the domain of partner_id -->
```

A comment before the tag does not count. A conditional expression
(`invisible="state != 'draft'"`) needs no comment.

`base`'s `TestInvisibleField.test_uncommented_invisible_field` (tagged `post_install`) fails a
`list` or `form` view that misses the comment; the other view types follow the rule with no core
test behind it. A module-scoped `--test-tags /<module>` run skips that test; tag
`/base:TestInvisibleField` to run it.

## Inheriting QWeb templates

> Plugin rule (not in the upstream text):

When an inheriting template (`t-inherit` on a client template, `inherit_id` on a server template)
inserts nodes with `position="before"` or `position="after"`, the inserted nodes must never land
between a node carrying `t-if`/`t-elif` and the next sibling carrying `t-elif`/`t-else`: the
original `t-elif`/`t-else` then binds to the inserted node and the chain breaks. So never use
`position="after"` on such a `t-if`/`t-elif` node, nor `position="before"` on such a
`t-elif`/`t-else` node. Insert with `position="inside"` on the parent, or wrap the whole chain instead.
Inserting a `t-elif` node into the chain is fine. `${CLAUDE_PLUGIN_ROOT}/scripts/verify-frontend.sh`
Tier 2 blocks the breaking form.
